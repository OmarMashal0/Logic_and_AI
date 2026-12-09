# Omar Mashal - 260680 | Backtracking solver
"""Graph colouring by recursive backtracking: choose, explore, un-choose (Lab 4).

A state is a partial colouring: colours[v] is the colour of vertex v, or 0 if
v is not coloured yet. Vertices are coloured in order 0, 1, 2, ...; a colour is
safe when no neighbour already has it.
"""
from time import perf_counter
from .models import (Graph, SolverSettings, SolverResult, Progress,
                     ProgressCallback, CancellationCheck)


class _Stopped(Exception):
    """Raised to stop the search: cancelled, time limit or call limit."""


class _Search:
    """The colouring being built, the counters and the limits of one search."""

    def __init__(self, graph, settings, started, progress, cancel):
        """Start with every vertex uncoloured (0) and all counters at zero."""
        self.graph, self.settings, self.started = graph, settings, started
        self.progress, self.cancel = progress, cancel
        self.deadline = started + settings.time_limit_s
        self.colours = [0] * graph.vertex_count
        self.calls = self.assignments = self.backtracks = 0
        self.last_progress = float("-inf")
        self.target = 1

    def check(self):
        """Stop if the user cancelled or the time is up."""
        if self.cancel is not None and self.cancel():
            raise _Stopped("cancelled")
        if perf_counter() >= self.deadline:
            raise _Stopped("time_limit")

    def emit(self, force=False, colouring=None):
        """Send progress to the GUI at most every 0.05 seconds, unless forced."""
        now = perf_counter()
        if self.progress is not None and (force or now - self.last_progress >= 0.05):
            values = tuple(self.colours) if colouring is None else tuple(colouring)
            self.progress(Progress((now - self.started) * 1000, self.calls,
                                   self.target, sum(c != 0 for c in values), values))
            self.last_progress = now

    def backtrack(self, vertex, k, used=0):
        """Recursive backtracking: choose, explore, un-choose.

        vertex: the next vertex to colour; vertices before it are coloured.
        k:      the colours allowed are 1..k.
        used:   the highest colour used so far.
        Returns a complete colouring, or None (a dead end: no colouring from here).
        """
        self.check()
        if self.settings.max_calls is not None and self.calls >= self.settings.max_calls:
            raise _Stopped("call_limit")
        self.calls += 1
        self.emit()
        if vertex == self.graph.vertex_count:
            return tuple(self.colours)                      # every vertex coloured: a solution
        neighbour_colours = {self.colours[n] for n in self.graph.adjacency[vertex]}
        # Try at most one new colour: colours are just names, so swapping two
        # colours gives the same answer, and trying both would repeat the work.
        for colour in range(1, min(k, used + 1) + 1):
            self.check()
            if colour in neighbour_colours:
                continue                                    # not safe: a neighbour has it
            self.colours[vertex] = colour                   # choose
            self.assignments += 1
            found = self.backtrack(vertex + 1, k, max(used, colour))  # explore
            if found is not None:
                return found
            self.colours[vertex] = 0                        # un-choose
            self.backtracks += 1
        return None                                         # dead end


def _greedy_colouring(graph):
    """Greedy (first-fit): give each vertex, in order, the lowest colour no neighbour has.

    Always valid and fast, so a stopped minimum search still returns a useful upper bound.
    """
    colours = [0] * graph.vertex_count
    for vertex in range(graph.vertex_count):
        neighbour_colours = {colours[n] for n in graph.adjacency[vertex]}
        colour = 1
        while colour in neighbour_colours:
            colour += 1
        colours[vertex] = colour
    return tuple(colours)


def solve(graph: Graph, settings: SolverSettings,
          progress_callback: ProgressCallback | None = None,
          should_cancel: CancellationCheck | None = None) -> SolverResult:
    """Colour the graph with at most k colours, or find the minimum number.

    Minimum goal: try k = 1, 2, 3, ... The first k that works is the minimum,
    because every smaller k was searched completely and failed.
    Fixed goal: try only the given k. A complete search that fails proves
    that k colours are impossible.
    A search stopped by a limit proves nothing. In the minimum goal it still
    returns a valid colouring: the greedy one, or a better one found.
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
            colouring = _greedy_colouring(graph)            # valid fallback if a limit stops the search
        for k in targets:
            search.check()
            tested.append(k)
            search.target = k
            search.colours[:] = [0] * graph.vertex_count
            search.emit(force=True)
            found = search.backtrack(0, k)
            # A complete colouring is kept even if the deadline passes now.
            if found is not None:
                colouring = found
                reason = "solution_found"
                proved = settings.goal == "minimum"
                if proved:
                    lower = len(set(found))
                break
            if settings.goal == "minimum":
                lower = k + 1                               # k colours are not enough
            else:
                infeasible = True
    except _Stopped as stop:
        reason = str(stop)
    valid = colouring is not None
    # The last progress update shows the colouring that is returned.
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
