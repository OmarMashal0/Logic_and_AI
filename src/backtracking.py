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
    """Solve a fixed-k decision problem, preserving original internal vertex order."""
    if settings.goal != "fixed_k":
        raise NotImplementedError("Minimum search is not available yet.")
    started = perf_counter()
    search = _Search(graph)
    colouring = search.search(0, settings.k)
    valid = colouring is not None
    return SolverResult(
        algorithm="backtracking", goal=settings.goal, target_k=settings.k,
        colouring=colouring, valid=valid,
        colours_used=len(set(colouring)) if valid else None,
        conflicts=0 if valid else None, elapsed_ms=(perf_counter() - started) * 1000,
        recursive_calls=search.calls, assignments=search.assignments,
        backtracks=search.backtracks,
        termination_reason="solution_found" if valid else "search_exhausted",
        infeasible=not valid, targets_tested=(settings.k,),
        time_limit_s=settings.time_limit_s, max_calls=settings.max_calls,
    )
