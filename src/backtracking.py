"""Exact colouring using Lab 4's choose, explore, un-choose pattern.

Search a fresh assignment for each increasing colour target. A stopped search
is not an exhausted search. Colour 0 means unassigned; display colours are 1..k.
"""
from time import perf_counter
from .models import (Graph, SolverSettings, SolverResult, Progress,
                     ProgressCallback, CancellationCheck)


class _Stopped(Exception):
    """Internal control flow for a deadline, cancellation or call budget."""


class _Search:
    """Mutable state private to one run; callbacks receive immutable snapshots."""

    def __init__(self, graph, settings, started, progress, cancel):
        """Create one shared deadline and counters for all attempted targets."""
        self.graph, self.settings, self.started = graph, settings, started
        self.progress, self.cancel = progress, cancel
        self.deadline = started + settings.time_limit_s
        self.colours = [0] * graph.vertex_count
        self.calls = self.assignments = self.backtracks = 0
        self.last_progress = float("-inf")
        self.target = 1

    def check(self):
        """Check elapsed/cancel limits, even while undoing an exhausted branch."""
        if self.cancel is not None and self.cancel():
            raise _Stopped("cancelled")
        if perf_counter() >= self.deadline:
            raise _Stopped("time_limit")

    def emit(self, force=False, colouring=None):
        """Publish at most 20 partial snapshots per second, plus target/final events."""
        now = perf_counter()
        if self.progress is not None and (force or now - self.last_progress >= 0.05):
            values = tuple(self.colours) if colouring is None else tuple(colouring)
            self.progress(Progress((now - self.started) * 1000, self.calls,
                                   self.target, sum(c != 0 for c in values), values))
            self.last_progress = now

    def search(self, index, k, used=0):
        """Choose a safe colour, explore recursively, and un-choose on failure."""
        self.check()
        if self.settings.max_calls is not None and self.calls >= self.settings.max_calls:
            raise _Stopped("call_limit")
        self.calls += 1
        self.emit()
        if index == self.graph.vertex_count:
            self.check()
            return tuple(self.colours)
        forbidden = {self.colours[v] for v in self.graph.adjacency[index]}
        # Rename symmetric colour classes canonically: only introduce used + 1.
        # Every feasible partition has such a labelling, so this preserves proofs.
        for colour in range(1, min(k, used + 1) + 1):
            self.check()
            if colour in forbidden:
                continue
            self.colours[index] = colour
            self.assignments += 1
            found = self.search(index + 1, k, max(used, colour))
            if found is not None:
                return found
            self.colours[index] = 0
            self.backtracks += 1
        return None


def solve(graph: Graph, settings: SolverSettings,
          progress_callback: ProgressCallback | None = None,
          should_cancel: CancellationCheck | None = None) -> SolverResult:
    """Solve fixed-k or prove a minimum; preserve feasible incumbents on cutoff.

    Pure Python, no Streamlit imports. Callback exceptions propagate to the caller.
    Call counts include terminal recursive calls and span every colour target.
    The trivial all-distinct colouring supplies a valid upper bound in minimum mode.
    """
    started = perf_counter()
    search = _Search(graph, settings, started, progress_callback, should_cancel)
    tested = []
    colouring = None
    reason = "search_exhausted"
    proved = infeasible = False
    lower = 1 if settings.goal == "minimum" else None
    targets = range(1, graph.vertex_count + 1) if settings.goal == "minimum" else (settings.k,)
    try:
        search.check()
        if settings.goal == "minimum":
            colouring = tuple(range(1, graph.vertex_count + 1))
        for k in targets:
            search.check()
            tested.append(k)
            search.target = k
            search.colours[:] = [0] * graph.vertex_count
            search.emit(force=True)
            found = search.search(0, k)
            search.check()
            if found is not None:
                colouring = found
                reason = "solution_found"
                proved = settings.goal == "minimum"
                if proved:
                    lower = len(set(found))
                break
            if settings.goal == "minimum":
                lower = k + 1
            else:
                infeasible = True
    except _Stopped as stop:
        reason = str(stop)
    valid = colouring is not None
    # Publish the returned complete incumbent rather than a stale partial branch.
    search.emit(force=True, colouring=colouring or (0,) * graph.vertex_count)
    return SolverResult(
        algorithm="backtracking", goal=settings.goal, target_k=settings.k,
        colouring=colouring, valid=valid,
        colours_used=len(set(colouring)) if valid else None,
        conflicts=0 if valid else None, elapsed_ms=(perf_counter() - started) * 1000,
        recursive_calls=search.calls, assignments=search.assignments,
        backtracks=search.backtracks, termination_reason=reason,
        minimum_proved=proved, infeasible=infeasible, lower_bound=lower,
        upper_bound=len(set(colouring)) if valid else None,
        targets_tested=tuple(tested), time_limit_s=settings.time_limit_s,
        max_calls=settings.max_calls,
    )
