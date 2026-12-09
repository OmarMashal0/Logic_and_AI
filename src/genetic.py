"""Fixed-target graph colouring with a genetic algorithm.

Chromosome indices follow the graph's vertex order, with colours from 1 to k.
Fitness is the number of conflicting edges. Lower scores are better.
"""

from math import isfinite
from random import Random
from time import perf_counter

from .graph_io import count_conflicts
from .models import SolverResult
from .reporting import lowest_unsuccessful_conflicts


# Nada - 256484 - GA Part 1 | Chromosome and population generation
def create_random_chromosome(graph, k, rng):
    """A random individual: one colour in 1..k for every vertex.

    chromosome[v] is the colour of vertex v, in the graph's vertex order.
    """
    if type(k) is not int or k < 1:
        raise ValueError("Colour limit must be a positive integer.")
    return [rng.randint(1, k) for _ in range(graph.vertex_count)]


def create_initial_population(graph, k, population_size, rng, use_greedy=False, *, greedy_count=None):
    """INITIALISE: greedy_count greedy individuals, then random ones up to population_size.

    use_greedy is a shortcut for greedy_count=1. The first greedy individual
    visits the vertices in order; the others use a shuffled order, so they differ.
    """
    if type(population_size) is not int or population_size < 1:
        raise ValueError("Population size must be a positive integer.")
    if greedy_count is None:
        greedy_count = 1 if use_greedy else 0
    if type(greedy_count) is not int or not 0 <= greedy_count <= population_size:
        raise ValueError("Greedy count must be an integer from zero to the population size.")

    population = []
    for i in range(greedy_count):
        population.append(create_greedy_chromosome(graph, k, rng if i > 0 else None))
    while len(population) < population_size:
        population.append(create_random_chromosome(graph, k, rng))
    return population


def create_greedy_chromosome(graph, k, rng=None):
    """A greedy individual: each vertex takes the colour that clashes with the
    fewest neighbours coloured so far (ties go to the lowest colour).

    Vertices are visited in graph order, or in a random order when rng is given.
    """
    if type(k) is not int or k < 1:
        raise ValueError("Colour limit must be a positive integer.")

    order = list(range(graph.vertex_count))
    if rng is not None:
        rng.shuffle(order)

    chromosome = [0] * graph.vertex_count        # 0 = not coloured yet
    for vertex in order:
        clashes = [0] * (k + 1)                  # clashes[c] = neighbours that already have colour c
        for neighbour in graph.adjacency[vertex]:
            clashes[chromosome[neighbour]] += 1  # clashes[0] counts uncoloured ones and is ignored
        best = 1
        for colour in range(2, k + 1):
            if clashes[colour] < clashes[best]:
                best = colour
        chromosome[vertex] = best
    return chromosome


# Nada - 256484 - GA Part 1 | Fitness and parent selection
def evaluate_fitness(graph, population):
    """EVALUATE: the number of conflicting edges of every individual (lower is better)."""
    return [count_conflicts(graph, chromosome) for chromosome in population]


def select_parent(population, scores, rng, method="tournament", *, tournament_size=2):
    """SELECT one parent and return its index in the population.

    method is "tournament", "roulette" or "rank". scores[i] is the number of
    conflicts of population[i], so a lower score is better.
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
    return _select_tournament(scores, rng, tournament_size)


def _select_tournament(scores, rng, size):
    """Tournament selection: pick `size` members at random; the fewest conflicts wins.

    Members are drawn with replacement, so any size works. A tie goes to the
    first one drawn.
    """
    picked = [rng.randrange(len(scores)) for _ in range(size)]
    return min(picked, key=lambda i: scores[i])


def _spin(weights, rng):
    """One spin of the roulette wheel, as in the lecture.

    Draw r in [0, S], where S is the sum of the weights. Walk through the
    population adding weights; when the running sum passes r, return that index.
    """
    r = rng.random() * sum(weights)
    running_sum = 0
    for i, weight in enumerate(weights):
        running_sum += weight
        if running_sum > r:
            return i
    return len(weights) - 1                      # only reached when r == S


def _select_roulette(scores, rng):
    """Roulette wheel selection with fitness 1 / (1 + conflicts).

    Like the TSP fitness in Lab 7 (inverse cost); the + 1 keeps a solution
    with zero conflicts from dividing by zero.
    """
    return _spin([1 / (1 + score) for score in scores], rng)


def _select_by_rank(scores, rng):
    """Rank selection: the best of n gets weight n, the next n - 1, and so on.

    Equal scores share the weight of the first place they reach.
    """
    weight_of_score = {}
    for position, score in enumerate(sorted(scores)):
        if score not in weight_of_score:
            weight_of_score[score] = len(scores) - position
    return _spin([weight_of_score[score] for score in scores], rng)


# Nada - 256484 - GA Part 1 | Population statistics and diversity
def population_statistics(scores):
    """The best (lowest), worst (highest) and average conflicts of one generation.

    All three are None for an empty list.
    """
    if not scores:
        return {"best": None, "worst": None, "average": None}
    return {"best": min(scores), "worst": max(scores), "average": sum(scores) / len(scores)}


def population_diversity(population):
    """The fraction of individuals that are different from each other (0.0 if empty).

    Only exact copies count as the same; [1, 2] and [2, 1] count as different.
    """
    if not population:
        return 0.0
    return len({tuple(chromosome) for chromosome in population}) / len(population)


# Eyad - 260727 - GA Part 2 | Crossover, mutation and next-generation creation

def crossover(parent_a, parent_b, crossover_rate, rng):
    """Return two independent children from equal-length parents.

    Apply single-point crossover with the given probability. Copy the
    parents if crossover is skipped or there is no interior split point.
    """
    if len(parent_a) > 1 and rng.random() < crossover_rate:
        split = rng.randrange(1, len(parent_a))
        return parent_a[:split] + parent_b[split:], parent_b[:split] + parent_a[split:]
    return parent_a.copy(), parent_b.copy()


def mutate(chromosome, k, mutation_rate, rng):
    """Mutate a child in place, applying mutation_rate to each vertex.

    Choose uniformly among the other colours in 1..k. A single-colour
    chromosome cannot mutate.
    """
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
    """Build a replacement population using the current chromosomes and scores.

    The best chromosome is copied first (elitism, as in Lab 7), so the best
    score never gets worse. Pairs of children fill the rest, keeping only one
    from the last pair if needed. A truthy stop callback returns the children
    built so far.
    """
    population_size = settings["population_size"]
    best = min(range(len(population)), key=lambda index: scores[index])
    children = [population[best].copy()]
    while len(children) < population_size:
        if stop is not None and stop():
            break
        parents = []
        for _ in range(2):
            index = select_parent(
                population,
                scores,
                rng,
                method=settings["selection_method"],
                tournament_size=settings["tournament_size"],
            )
            parents.append(population[index])
        for child in crossover(parents[0], parents[1], settings["crossover_rate"], rng):
            mutate(child, settings["k"], settings["mutation_rate"], rng)
            children.append(child)
            if len(children) == population_size:
                break
    return children


# Nada - 256484 - GA Part 1 | Shared evolutionary settings validation
def validate_ga_settings(settings):
    """Raise ValueError for invalid values in a complete GA configuration.

    The settings form and both evolutionary solvers share these bounds.
    """
    positive_integers = {
        "k": "Colour target", "population_size": "Population size",
        "max_generations": "Maximum generations", "tournament_size": "Tournament size",
    }
    for key, label in positive_integers.items():
        value = settings[key]
        if type(value) is not int or value < 1:
            raise ValueError(f"{label} must be a positive integer.")

    seconds = settings["time_limit_s"]
    if type(seconds) not in (int, float) or not isfinite(seconds) or seconds <= 0:
        raise ValueError("Time limit must be positive, finite seconds.")
    for key, label in (("mutation_rate", "Mutation rate"), ("crossover_rate", "Crossover rate")):
        value = settings[key]
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ValueError(f"{label} must be between 0 and 1.")

    if settings["selection_method"] not in ("tournament", "roulette", "rank"):
        raise ValueError("Choose Tournament, Roulette Wheel or Rank-Based selection.")
    greedy_count = settings["greedy_count"]
    if type(greedy_count) is not int or not 0 <= greedy_count <= settings["population_size"]:
        raise ValueError("Greedy chromosome count must be between zero and the population size.")
    if type(settings["seed"]) is not int:
        raise ValueError("Random seed must be an integer.")


# Eyad - 260727 - GA Part 2 | Evolution, termination and cancellation
def solve(graph, settings, *, should_cancel=None, on_progress=None):
    """Return a SolverResult and generation history for a fixed colour target.

    Each row records runtime in milliseconds, fitness statistics, diversity
    and the best conflict count seen so far. Rows describe fully scored
    populations. The initial population is generation 0 and is excluded
    from the generation limit and completed-generation count.

    Check should_cancel and the deadline cooperatively. Initial population
    creation runs to completion. A stop observed when a solution is found
    takes priority, while the result retains the best chromosome scored.

    Call on_progress with the generation index, best conflicts and an optional
    new history row. All three values are None during initialisation.
    """
    return solve_evolution(graph, settings, should_cancel=should_cancel, on_progress=on_progress)


# Hasnaa - 260759 - MA Part 2 | Reuse the evolution loop for MA repair
def solve_evolution(graph, settings, *, should_cancel=None, on_progress=None,
                    algorithm="ga", repair=None):
    """Score generation 0 as created, then optionally repair each offspring.

    Leaving the initial population untouched preserves the chosen seeding method.
    The repair hook receives the child and the same stop check used by evolution.
    A repaired child is scored even if repair stopped early, so its accepted
    improvements can still be retained in the result.
    """
    validate_ga_settings(settings)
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
        if on_progress is not None:
            on_progress(None, None, None)
        population = create_initial_population(
            graph, k, population_size, rng, greedy_count=settings["greedy_count"],
        )
    while reason is None:
        if on_progress is not None:
            on_progress(generation, best_conflicts, None)
        scores = []
        for index, chromosome in enumerate(population):
            reason = stop_reason()
            if reason is not None:
                break
            # Hasnaa - 260759 - MA Part 2 | Repair offspring before fitness evaluation
            if repair is not None and generation > 0:
                chromosome = repair(chromosome, stop_reason)
                population[index] = chromosome
            conflicts = evaluate_fitness(graph, [chromosome])[0]
            scores.append(conflicts)
            if best_conflicts is None or conflicts < best_conflicts:
                best_colouring = tuple(chromosome)
                best_conflicts = conflicts
                if on_progress is not None:
                    on_progress(generation, best_conflicts, None)
            if conflicts == 0:
                reason = stop_reason() or "solution_found"
                break

        if len(scores) == population_size:
            history.append({
                "generation": generation,
                "elapsed_ms": (perf_counter() - started) * 1000,
                **population_statistics(scores),
                "diversity": population_diversity(population),
                "best_conflicts": best_conflicts,
            })
            if on_progress is not None:
                on_progress(generation, best_conflicts, history[-1])
        if reason is None:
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
    if algorithm == "ma":
        parameters += ("repair_iterations",)
    result = SolverResult(
        algorithm=algorithm, goal="fixed_k", target_k=k, colouring=best_colouring,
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


# Eyad - 260727 - GA Part 2 | Repeated runs
def run_repeated(graph, settings, seeds, *, should_cancel=None, on_progress=None):
    """Return results, matching histories and the lowest unsuccessful score.

    Each supplied seed replaces the configured seed for one independent run.
    Stop starting runs after cancellation. Progress adds the one-based run
    number to each update. The lowest score is None when unavailable.
    """
    return run_evolution_batch(solve, graph, settings, seeds,
                               should_cancel=should_cancel, on_progress=on_progress)


# Hasnaa - 260759 - MA Part 2 | Share the seeded batch driver
def run_evolution_batch(solver, graph, settings, seeds, *, should_cancel=None, on_progress=None):
    """Run one evolutionary search per seed using the existing progress format."""
    results = []
    histories = []
    for run_number, seed in enumerate(seeds, start=1):
        if should_cancel is not None and should_cancel():
            break
        report = None
        if on_progress is not None:
            def report(generation, best_conflicts, row):
                """Forward one progress update with this run's number."""
                on_progress(run_number, generation, best_conflicts, row)

        result, history = solver(graph, {**settings, "seed": seed},
                                 should_cancel=should_cancel, on_progress=report)
        results.append(result)
        histories.append(history)
        if result.termination_reason == "cancelled":
            break
    return results, histories, lowest_unsuccessful_conflicts(results)
