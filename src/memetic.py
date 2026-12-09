"""Combine genetic evolution with hill climbing on offspring."""

from .genetic import run_evolution_batch, solve_evolution
from .local_search import hill_climb


# Hasnaa - 260759 - MA Part 2 | Memetic search and repeated runs
# TODO(Ziad Mostafa - 257403): rewrite this section; then it becomes his
def solve(graph, settings, *, should_cancel=None, on_progress=None):
    """Return a SolverResult and fully scored generation history.

    The repair limit is the maximum number of improving moves per child.
    Zero disables repair. Generation 0 is scored as created. Repair checks
    cancellation and the deadline between vertices.
    """
    limit = settings["repair_iterations"]
    if type(limit) is not int or limit < 0:
        raise ValueError("Repair iteration limit must be a nonnegative integer.")

    def repair(chromosome, stop):
        """Hill-climb one child with this run's colour target and move limit."""
        return hill_climb(graph, chromosome, settings["k"], limit, stop=stop)

    return solve_evolution(graph, settings, algorithm="ma", repair=repair if limit else None,
                           should_cancel=should_cancel, on_progress=on_progress)


def run_repeated(graph, settings, seeds, *, should_cancel=None, on_progress=None):
    """Return MA results, generation histories and the lowest unsuccessful score."""
    return run_evolution_batch(solve, graph, settings, seeds,
                               should_cancel=should_cancel, on_progress=on_progress)
