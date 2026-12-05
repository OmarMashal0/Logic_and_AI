# Genetic Algorithm (GA)
# Nada - 256484 - Part 1
# Eyad - 260727 - Part 2

# ========================================
# Nada's Part - GA Part 1
# ========================================

"""Build random and greedy graph-colouring chromosomes and populations.

Score chromosomes by edge conflicts, select parents with a caller-supplied
random generator, and summarize population fitness, diversity, and the lowest
conflict count across unsuccessful runs.
"""

from .graph_io import count_conflicts
from .reporting import is_success


# Chromosomes and initial population
def create_random_chromosome(graph, k, rng):
    """Return one random colour in 1..k for each vertex."""
    if type(k) is not int or k < 1:
        raise ValueError("Colour limit must be a positive integer.")

    chromosome = []
    for _ in range(graph.vertex_count):
        chromosome.append(rng.randint(1, k))
    return chromosome


def create_initial_population(graph, k, population_size, rng, use_greedy=False, *, greedy_count=None):
    """Build a population with greedy seeds and random remaining members.

    An explicit greedy_count, including zero, takes precedence over use_greedy.
    When greedy_count is None, use_greedy adds one seed if true and zero otherwise.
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
    # Vary the vertex order for additional greedy seeds.
    for _ in range(1, greedy_count):
        population.append(create_greedy_chromosome(graph, k, rng))
    while len(population) < population_size:
        population.append(create_random_chromosome(graph, k, rng))
    return population


# Greedy initialization
def create_greedy_chromosome(graph, k, rng=None):
    """Give each vertex the colour with the fewest already-coloured neighbours."""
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
            if colour != 0:
                neighbour_counts[colour] = neighbour_counts.get(colour, 0) + 1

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
    """Return conflict counts in population order. Lower is better."""
    scores = []
    for chromosome in population:
        scores.append(count_conflicts(graph, chromosome))
    return scores


def select_parent(population, scores, rng, method="tournament", *, tournament_size=2):
    """Return a parent index using tournament, roulette, or rank selection.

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
    """Draw with weights of 1 / (1 + conflicts)."""
    weights = []
    for score in scores:
        weights.append(1 / (1 + score))
    return rng.choices(range(len(scores)), weights=weights)[0]


def _select_by_rank(scores, rng):
    """Draw by rank, giving equal scores equal weights."""
    weights_by_score = {}
    for position, score in enumerate(sorted(scores)):
        if score not in weights_by_score:
            weights_by_score[score] = len(scores) - position

    weights = []
    for score in scores:
        weights.append(weights_by_score[score])
    return rng.choices(range(len(scores)), weights=weights)[0]


# Population statistics
def population_statistics(scores):
    """Return best, worst, and average fitness, or None values for empty scores."""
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
    """Return the lowest recorded conflict count among unsuccessful runs."""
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
