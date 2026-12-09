"""Repair GA-compatible chromosomes for the MA with hill climbing."""

from .graph_io import count_conflicts
from .models import Graph


# Ziad Mostafa - 257403 - MA Part 1
# Hill climbing repair.
def hill_climb(
    graph: Graph, chromosome: list[int] | tuple[int, ...], k: int, max_iterations: int,
    *, stop=None,
) -> list[int]:
    """Return an improved copy of a complete chromosome with colours in 1..k.

    Each iteration applies the single recolouring that removes the most
    conflicts. Ties favour the first vertex and lowest colour. Stop at zero
    conflicts, a local minimum, or the limit on accepted moves. A zero limit
    validates and copies the chromosome without applying a move.
    Check stop between vertices and return the best colouring reached so far.
    """
    if type(k) is not int or k < 1:
        raise ValueError("Colour limit must be a positive integer.")
    if type(max_iterations) is not int or max_iterations < 0:
        raise ValueError("Repair iteration limit must be a nonnegative integer.")
    if not isinstance(chromosome, (list, tuple)):
        raise ValueError("Repair requires a complete list or tuple of colours.")

    colouring = list(chromosome)
    if any(type(colour) is int and colour > k for colour in colouring):
        raise ValueError("Repair colours must be within the colour limit.")
    # The shared counter validates length, integer colours and the lower bound.
    conflicts = count_conflicts(graph, colouring)

    for _ in range(max_iterations):
        if conflicts == 0:
            break
        best_vertex = best_colour = None
        best_reduction = 0
        for vertex, neighbours in enumerate(graph.adjacency):
            # Hasnaa - 260759 - MA Part 2 | Check the MA stop signal during repair
            if stop is not None and stop():
                return colouring
            # Ziad Mostafa - 257403 - MA Part 1 | Hill climbing repair
            neighbour_counts = {}
            for neighbour in neighbours:
                colour = colouring[neighbour]
                neighbour_counts[colour] = neighbour_counts.get(colour, 0) + 1

            # Only a vertex with a same-colour neighbour can reduce conflicts.
            current_conflicts = neighbour_counts.get(colouring[vertex], 0)
            if current_conflicts <= best_reduction:
                continue
            for colour in range(1, k + 1):
                new_conflicts = neighbour_counts.get(colour, 0)
                reduction = current_conflicts - new_conflicts
                if reduction > best_reduction:
                    best_vertex, best_colour = vertex, colour
                    best_reduction = reduction
                if new_conflicts == 0:
                    break

        if best_vertex is None:
            break
        colouring[best_vertex] = best_colour
        conflicts -= best_reduction
    return colouring
