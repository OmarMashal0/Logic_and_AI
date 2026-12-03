import itertools
import unittest
from src.models import Graph, SolverSettings
from src.graph_io import validate_colouring
from src import backtracking

TRIANGLE = Graph(3, ((0, 1), (1, 2), (0, 2)))


class FixedSearchTests(unittest.TestCase):
    def test_fixed_target(self):
        self.assertTrue(hasattr(backtracking, "solve"), "Backtracking is missing")
        result = backtracking.solve(TRIANGLE, SolverSettings(goal="fixed_k", k=3))
        self.assertTrue(validate_colouring(TRIANGLE, result.colouring, 3))
        self.assertTrue(result.valid)
        self.assertFalse(result.minimum_proved)
        self.assertGreater(result.recursive_calls, 0)
        failed = backtracking.solve(TRIANGLE, SolverSettings(goal="fixed_k", k=2))
        self.assertTrue(failed.infeasible)
        self.assertIsNone(failed.colouring)
        self.assertIsNone(failed.conflicts)

    def test_all_four_vertex_graphs_against_enumeration(self):
        self.assertTrue(hasattr(backtracking, "solve"), "Backtracking is missing")
        pairs = list(itertools.combinations(range(4), 2))
        for bits in range(1 << len(pairs)):
            graph = Graph(4, tuple(e for i, e in enumerate(pairs) if bits & (1 << i)))
            for k in (1, 2, 3, 4):
                expected = any(all(c[u] != c[v] for u, v in graph.edges)
                               for c in itertools.product(range(1, k + 1), repeat=4))
                result = backtracking.solve(graph, SolverSettings(goal="fixed_k", k=k))
                self.assertEqual(result.valid, expected, (bits, k))
                if expected:
                    self.assertTrue(validate_colouring(graph, result.colouring, k))


class MinimumTests(unittest.TestCase):
    def test_minimum_known_graphs(self):
        cases = [(TRIANGLE, 3), (Graph(4, ((0, 1), (1, 2), (2, 3), (0, 3))), 2),
                 (Graph(4), 1), (Graph(5, ((0, 1), (1, 2), (0, 2), (3, 4))), 3)]
        for graph, expected in cases:
            result = backtracking.solve(graph, SolverSettings())
            self.assertTrue(result.minimum_proved)
            self.assertEqual(result.colours_used, expected)
            self.assertEqual(result.lower_bound, expected)
            self.assertEqual(result.upper_bound, expected)
            self.assertEqual(result.targets_tested, tuple(range(1, expected + 1)))
            self.assertTrue(validate_colouring(graph, result.colouring))
