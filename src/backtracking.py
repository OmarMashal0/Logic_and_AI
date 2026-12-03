"""Exact colouring using Lab 4's choose, explore, un-choose pattern."""
from time import perf_counter
from .models import Graph, SolverSettings, SolverResult


class _Search:
    """Mutable state private to one run, never shared across GUI sessions."""

    def __init__(self, graph: Graph):
        """Start counters and allocate one assignment array."""
        self.graph = graph
        self.colours = [0] * graph.vertex_count
        self.calls = self.assignments = self.backtracks = 0

    def search(self, index: int, k: int, used: int = 0) -> tuple[int, ...] | None:
        """Try safe colours, recurse, and undo on failure; None means exhausted."""
        self.calls += 1
        if index == self.graph.vertex_count:
            return tuple(self.colours)
        forbidden = {self.colours[v] for v in self.graph.adjacency[index]}
        # Colour names are interchangeable. Introduce only the next unused label.
        # This skips equivalent renamings without dropping any feasible colouring.
        for colour in range(1, min(k, used + 1) + 1):
            if colour in forbidden:
                continue
            self.colours[index] = colour                 # choose
            self.assignments += 1
            found = self.search(index + 1, k, max(used, colour))  # explore
            if found is not None:
                return found
            self.colours[index] = 0                      # un-choose
            self.backtracks += 1
        return None


def solve(graph: Graph, settings: SolverSettings) -> SolverResult:
    """Find a fixed-k colouring or prove a minimum by exhausting smaller targets."""
    started = perf_counter()
    search = _Search(graph)
    targets = range(1, graph.vertex_count + 1) if settings.goal == "minimum" else (settings.k,)
    tested = []
    colouring = None
    for k in targets:
        tested.append(k)
        search.colours[:] = [0] * graph.vertex_count
        colouring = search.search(0, k)
        if colouring is not None:
            break
    valid = colouring is not None
    proved = valid and settings.goal == "minimum"
    return SolverResult(
        algorithm="backtracking", goal=settings.goal, target_k=settings.k,
        colouring=colouring, valid=valid,
        colours_used=len(set(colouring)) if valid else None,
        conflicts=0 if valid else None, elapsed_ms=(perf_counter() - started) * 1000,
        recursive_calls=search.calls, assignments=search.assignments,
        backtracks=search.backtracks,
        termination_reason="solution_found" if valid else "search_exhausted",
        minimum_proved=proved, infeasible=not valid,
        lower_bound=len(set(colouring)) if proved else None,
        upper_bound=len(set(colouring)) if valid else None,
        targets_tested=tuple(tested), time_limit_s=settings.time_limit_s,
        max_calls=settings.max_calls,
    )
