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

from math import isfinite
from random import Random
from time import perf_counter

from .models import SolverResult


def crossover(parent_a, parent_b, crossover_rate, rng):
    """Return two independent children using single-point crossover."""
    if len(parent_a) > 1 and rng.random() < crossover_rate:
        split = rng.randrange(1, len(parent_a))
        return parent_a[:split] + parent_b[split:], parent_b[:split] + parent_a[split:]
    return parent_a.copy(), parent_b.copy()


def mutate(chromosome, k, mutation_rate, rng):
    """Mutate a child in place by choosing a different colour per selected gene."""
    if k == 1 or mutation_rate == 0:
        return
    for vertex, colour in enumerate(chromosome):
        if rng.random() < mutation_rate:
            new_colour = rng.randint(1, k - 1)
            # Skip the current colour without changing the other probabilities.
            if new_colour >= colour:
                new_colour += 1
            chromosome[vertex] = new_colour


def create_next_generation(population, scores, settings, rng, *, stop=None):
    """Build the next population, returning partial children if stopped."""
    population_size = settings["population_size"]
    children = []
    while len(children) < population_size:
        if stop is not None and stop():
            break
        parents = []
        for _ in range(2):
            index = select_parent(
                population, scores, rng, method=settings["selection_method"],
                tournament_size=settings["tournament_size"],
            )
            parents.append(population[index])
        for child in crossover(parents[0], parents[1], settings["crossover_rate"], rng):
            mutate(child, settings["k"], settings["mutation_rate"], rng)
            children.append(child)
            if len(children) == population_size:
                break
    return children


def _validate_run_settings(settings):
    """Raise ValueError for out-of-range or unsupported GA settings."""
    for key in ("k", "population_size", "max_generations", "tournament_size"):
        if type(settings[key]) is not int or settings[key] < 1:
            raise ValueError(f"{key} must be a positive integer.")
    for key in ("crossover_rate", "mutation_rate"):
        rate = settings[key]
        if type(rate) not in (int, float) or not 0 <= rate <= 1:
            raise ValueError(f"{key} must be between 0 and 1.")
    seconds = settings["time_limit_s"]
    if type(seconds) not in (int, float) or not isfinite(seconds) or seconds <= 0:
        raise ValueError("Time limit must be positive, finite seconds.")
    greedy_count = settings["greedy_count"]
    if type(greedy_count) is not int or not 0 <= greedy_count <= settings["population_size"]:
        raise ValueError("Greedy count must be between zero and the population size.")
    if settings["selection_method"] not in ("tournament", "roulette", "rank"):
        raise ValueError("Selection method must be tournament, roulette, or rank.")
    if type(settings["seed"]) is not int:
        raise ValueError("Random seed must be an integer.")


def solve(graph, settings, *, should_cancel=None):
    """Return the best result and history for a fixed colour target.

    History starts at generation 0 and includes each fully scored population.
    """
    _validate_run_settings(settings)
    k = settings["k"]
    population_size = settings["population_size"]
    rng = Random(settings["seed"])
    started = perf_counter()
    deadline = started + settings["time_limit_s"]
    stopped = None

    def stop_reason():
        """Remember the first cancellation or time-limit signal."""
        nonlocal stopped
        if stopped is None:
            if should_cancel is not None and should_cancel():
                stopped = "cancelled"
            elif perf_counter() >= deadline:
                stopped = "time_limit"
        return stopped

    history = []
    best_colouring = best_conflicts = None
    generation = 0
    reason = stop_reason()
    if reason is None:
        population = create_initial_population(
            graph, k, population_size, rng, greedy_count=settings["greedy_count"],
        )
    while reason is None:
        scores = []
        for chromosome in population:
            reason = stop_reason()
            if reason is not None:
                break
            conflicts = evaluate_fitness(graph, [chromosome])[0]
            scores.append(conflicts)
            if best_conflicts is None or conflicts < best_conflicts:
                best_colouring = tuple(chromosome)
                best_conflicts = conflicts

        if len(scores) == population_size:
            history.append({
                "generation": generation,
                "elapsed_ms": (perf_counter() - started) * 1000,
                **population_statistics(scores),
                "diversity": population_diversity(population),
                "best_conflicts": best_conflicts,
            })
        if best_conflicts == 0:
            reason = "solution_found"
        elif reason is None:
            reason = stop_reason()
            if reason is None and generation == settings["max_generations"]:
                reason = "generation_limit"
        if reason is not None:
            break

        population = create_next_generation(population, scores, settings, rng, stop=stop_reason)
        if len(population) < population_size:
            reason = stop_reason()
            break
        generation += 1

    parameters = (
        "population_size", "greedy_count", "selection_method", "tournament_size",
        "crossover_rate", "mutation_rate", "max_generations",
    )
    result = SolverResult(
        algorithm="ga", goal="fixed_k", target_k=k, colouring=best_colouring,
        valid=best_conflicts == 0,
        colours_used=None if best_colouring is None else len(set(best_colouring)),
        conflicts=best_conflicts, elapsed_ms=(perf_counter() - started) * 1000,
        recursive_calls=0, assignments=0, backtracks=0, termination_reason=reason,
        targets_tested=(k,) if best_colouring is not None else (),
        time_limit_s=settings["time_limit_s"],
        generations_completed=max(0, len(history) - 1), seed=settings["seed"],
        parameters=tuple((key, settings[key]) for key in parameters),
    )
    return result, history


def run_repeated(graph, settings, seeds, *, should_cancel=None):
    """Return results and histories in seed order, plus the lowest failed score."""
    results = []
    histories = []
    for seed in seeds:
        if should_cancel is not None and should_cancel():
            break
        result, history = solve(graph, {**settings, "seed": seed}, should_cancel=should_cancel)
        results.append(result)
        histories.append(history)
        if result.termination_reason == "cancelled":
            break
    return results, histories, lowest_unsuccessful_conflicts(results)
