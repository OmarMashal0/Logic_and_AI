# Genetic Algorithm (GA)
# Nada - 256484 - Part 1
# Eyad - 260727 - Part 2

# ========================================
# Nada's Part - GA Part 1
# ========================================

"""Provide GA population, fitness, selection, and reporting helpers.

Chromosome indices follow the graph's vertex order, with colours from 1 to k.
The caller supplies the random generator so a run can be reproduced.
"""

from .graph_io import count_conflicts
from .reporting import is_success


# Chromosomes and initial population
def create_random_chromosome(graph, k, rng):
    """Use rng to return one random colour in 1..k for every graph vertex."""
    if type(k) is not int or k < 1:
        raise ValueError("Colour limit must be a positive integer.")

    chromosome = []
    for _ in range(graph.vertex_count):
        chromosome.append(rng.randint(1, k))
    return chromosome


def create_initial_population(graph, k, population_size, rng, use_greedy=False, *, greedy_count=None):
    """Return population_size independent chromosomes using the supplied rng.

    An explicit greedy_count, including zero, overrides use_greedy.
    Otherwise use_greedy selects one greedy seed or none. Random chromosomes
    fill the remaining slots.
    """
    if type(population_size) is not int or population_size < 1:
        raise ValueError("Population size must be a positive integer.")
    if greedy_count is None:
        greedy_count = 1 if use_greedy else 0
    if type(greedy_count) is not int or not 0 <= greedy_count <= population_size:
        raise ValueError("Greedy count must be an integer from zero to the population size.")

    population = []
    if greedy_count > 0:
        population.append(create_greedy_chromosome(graph, k))
    # Shuffle later seeds so they can explore different assignments.
    for _ in range(1, greedy_count):
        population.append(create_greedy_chromosome(graph, k, rng))
    while len(population) < population_size:
        population.append(create_random_chromosome(graph, k, rng))
    return population


# Greedy initialization
def create_greedy_chromosome(graph, k, rng=None):
    """Return a chromosome that minimises immediate conflicts at each vertex.

    Visit vertices in graph order unless rng is supplied. Ties favour the
    lowest colour, and the chromosome is returned in graph order either way.
    """
    if type(k) is not int or k < 1:
        raise ValueError("Colour limit must be a positive integer.")

    vertices = list(range(graph.vertex_count))
    if rng is not None:
        rng.shuffle(vertices)

    chromosome = [0] * graph.vertex_count
    for vertex in vertices:
        neighbour_counts = {}
        for neighbour in graph.adjacency[vertex]:
            colour = chromosome[neighbour]
            # Zero marks an uncoloured vertex, so it cannot cause a conflict yet.
            if colour != 0:
                neighbour_counts[colour] = neighbour_counts.get(colour, 0) + 1

        # Stop at the first conflict-free colour; the strict < keeps ties on the lowest colour.
        best_colour = 1
        fewest_conflicts = neighbour_counts.get(best_colour, 0)
        for colour in range(2, k + 1):
            if fewest_conflicts == 0:
                break
            conflicts = neighbour_counts.get(colour, 0)
            if conflicts < fewest_conflicts:
                best_colour = colour
                fewest_conflicts = conflicts
        chromosome[vertex] = best_colour
    return chromosome


# Fitness and parent selection
def evaluate_fitness(graph, population):
    """Return one edge-conflict count per chromosome in population order."""
    scores = []
    for chromosome in population:
        scores.append(count_conflicts(graph, chromosome))
    return scores


def select_parent(population, scores, rng, method="tournament", *, tournament_size=2):
    """Return a parent index using tournament, roulette, or rank selection.

    Scores must align with the population, and fewer conflicts means better
    fitness. Use the supplied rng for all draws.
    Tournament selection draws tournament_size candidates with replacement.
    The lowest score wins, with ties going to the first drawn candidate.
    Tournament size applies only to tournament selection.
    """
    if not population or len(population) != len(scores):
        raise ValueError("Selection requires one score per chromosome in a nonempty population.")

    if method == "roulette":
        return _select_roulette(scores, rng)
    if method == "rank":
        return _select_by_rank(scores, rng)
    if method != "tournament":
        raise ValueError("Selection method must be tournament, roulette, or rank.")

    if type(tournament_size) is not int or tournament_size < 1:
        raise ValueError("Tournament size must be a positive integer.")

    best = rng.randrange(len(population))
    for _ in range(tournament_size - 1):
        candidate = rng.randrange(len(population))
        if scores[candidate] < scores[best]:
            best = candidate
    return best


def _select_roulette(scores, rng):
    """Draw a parent index with inverse-conflict weights."""
    weights = []
    for score in scores:
        # The offset gives a zero-conflict chromosome a finite weight.
        weights.append(1 / (1 + score))
    return rng.choices(range(len(scores)), weights=weights)[0]


def _select_by_rank(scores, rng):
    """Draw a parent index by rank, giving equal scores equal weights."""
    weights_by_score = {}
    for position, score in enumerate(sorted(scores)):
        # Tied scores share the weight of their first sorted position.
        if score not in weights_by_score:
            weights_by_score[score] = len(scores) - position

    weights = []
    for score in scores:
        weights.append(weights_by_score[score])
    return rng.choices(range(len(scores)), weights=weights)[0]


# Population statistics
def population_statistics(scores):
    """Return best (lowest), worst (highest), and mean conflict counts.

    Each statistic is None when scores is empty.
    """
    if not scores:
        return {"best": None, "worst": None, "average": None}
    return {"best": min(scores), "worst": max(scores), "average": sum(scores) / len(scores)}


def population_diversity(population):
    """Return the fraction of distinct chromosomes, or 0.0 for an empty population.

    This counts exact assignments. Colour relabellings count as distinct, and
    the metric does not measure how many genes differ between chromosomes.
    """
    if not population:
        return 0.0

    distinct = set()
    for chromosome in population:
        distinct.add(tuple(chromosome))
    return len(distinct) / len(population)


# Results across runs
def lowest_unsuccessful_conflicts(results):
    """Return the lowest conflict count among comparable unsuccessful runs.

    Ignore unavailable counts and return None if no eligible count exists.
    """
    lowest = None
    for result in results:
        if is_success(result) or result.conflicts is None:
            continue
        if lowest is None or result.conflicts < lowest:
            lowest = result.conflicts
    return lowest


# ========================================
# Eyad's Part - GA Part 2
# ========================================
