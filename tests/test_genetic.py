"""Small checks for the GA and MA operators, in the style of the Lab 7 tests."""
import itertools
import unittest
from random import Random

from src import genetic, memetic
from src.graph_io import count_conflicts, validate_colouring
from src.local_search import hill_climb
from src.models import Graph

TRIANGLE = Graph(3, ((0, 1), (1, 2), (0, 2)))
PETERSEN = Graph(10, ((0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (0, 5), (1, 6), (2, 7),
                      (3, 8), (4, 9), (5, 7), (7, 9), (6, 9), (6, 8), (5, 8)))


def settings(**changes):
    """GA settings with the app's defaults, changed where asked."""
    base = dict(k=3, population_size=30, greedy_count=0, selection_method="tournament",
                tournament_size=2, crossover_rate=0.8, mutation_rate=0.05,
                max_generations=200, time_limit_s=30.0, seed=42, repair_iterations=3)
    base.update(changes)
    return base


class OperatorTests(unittest.TestCase):
    def test_single_point_crossover_swaps_tails(self):
        class Fixed(Random):
            def random(self):
                return 0.0          # always cross over

            def randrange(self, start, stop=None):
                return 2            # cut after two genes
        a, b = [1, 1, 1, 1], [2, 2, 2, 2]
        self.assertEqual(genetic.crossover(a, b, 1.0, Fixed()), ([1, 1, 2, 2], [2, 2, 1, 1]))
        self.assertEqual(genetic.crossover(a, b, 0.0, Random(0)), (a, b))

    def test_mutation_always_picks_a_different_colour(self):
        chromosome = [1, 2, 3] * 100
        genetic.mutate(chromosome, 3, 1.0, Random(0))
        self.assertTrue(all(new != old for new, old in zip(chromosome, [1, 2, 3] * 100)))
        unchanged = [1, 2, 3]
        genetic.mutate(unchanged, 3, 0.0, Random(0))
        self.assertEqual(unchanged, [1, 2, 3])

    def test_tournament_returns_the_lowest_score_drawn(self):
        scores = [5, 0, 3, 9]
        picks = {genetic.select_parent([[c] for c in range(4)], scores, Random(s),
                                       tournament_size=4) for s in range(50)}
        self.assertIn(1, picks)                # the best is drawn and wins at least once
        for method in ("roulette", "rank"):
            counts = [0] * 4
            rng = Random(1)
            for _ in range(4000):
                counts[genetic.select_parent([[c] for c in range(4)], scores, rng, method)] += 1
            self.assertEqual(counts.index(max(counts)), 1, method)   # fewest conflicts picked most

    def test_elitism_keeps_the_best_chromosome(self):
        population = [[1, 1, 1], [1, 2, 3], [2, 2, 2]]
        scores = genetic.evaluate_fitness(TRIANGLE, population)
        children = genetic.create_next_generation(population, scores, settings(population_size=3), Random(0))
        self.assertEqual(children[0], [1, 2, 3])
        self.assertEqual(len(children), 3)


class SolverTests(unittest.TestCase):
    def test_ga_and_ma_colour_the_petersen_graph_with_three_colours(self):
        for solver in (genetic, memetic):
            result, history = solver.solve(PETERSEN, settings())
            self.assertEqual(result.termination_reason, "solution_found", solver.__name__)
            self.assertTrue(validate_colouring(PETERSEN, result.colouring, 3))
            bests = [row["best"] for row in history]
            self.assertEqual(bests, sorted(bests, reverse=True), "with elitism the best never gets worse")

    def test_same_seed_same_run(self):
        first, history = genetic.solve(PETERSEN, settings(k=2, max_generations=20))
        again, _ = genetic.solve(PETERSEN, settings(k=2, max_generations=20))
        self.assertEqual((first.colouring, first.conflicts), (again.colouring, again.conflicts))
        # Petersen has 5-cycles, so k = 2 never succeeds: all 21 generations are scored.
        bests = [row["best"] for row in history]
        self.assertEqual(len(bests), 21)
        self.assertEqual(bests, sorted(bests, reverse=True), "with elitism the best never gets worse")

    def test_failed_heuristic_run_is_not_called_infeasible(self):
        result, _ = genetic.solve(TRIANGLE, settings(k=2, max_generations=5))
        self.assertEqual(result.termination_reason, "generation_limit")
        self.assertFalse(result.valid)
        self.assertFalse(result.infeasible)
        self.assertGreater(result.conflicts, 0)

    def test_hill_climbing_only_takes_improving_moves(self):
        for colours in itertools.product((1, 2, 3), repeat=4):
            graph = Graph(4, ((0, 1), (1, 2), (2, 3), (0, 3)))
            repaired = hill_climb(graph, list(colours), 3, 10)
            self.assertLessEqual(count_conflicts(graph, repaired), count_conflicts(graph, colours))


if __name__ == "__main__":
    unittest.main()
