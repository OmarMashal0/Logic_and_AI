import unittest
from src.models import Graph
from src import graph_io
from src.local_search import hill_climb


class ColouringTests(unittest.TestCase):
    def test_complete_assignment_validation(self):
        self.assertTrue(hasattr(graph_io, "validate_colouring"), "Colouring validator is missing")
        graph = Graph(3, ((0, 1), (1, 2), (0, 2)))
        self.assertTrue(graph_io.validate_colouring(graph, (1, 2, 3), 3))
        self.assertFalse(graph_io.validate_colouring(graph, (1, 2, 1), 3))
        for colours in [(1, 2), (1, 0, 2), (1, 2, True), (1, 2, 4)]:
            self.assertFalse(graph_io.validate_colouring(graph, colours, 3))
        self.assertEqual(graph_io.count_conflicts(graph, (1, 1, 1)), 3)
        with self.assertRaises(ValueError):
            graph_io.count_conflicts(graph, (1, 0, 2))

    def test_cancelled_repair_keeps_an_accepted_improvement(self):
        graph = Graph(4, ((0, 1), (1, 2), (2, 3)))
        original = [1, 1, 1, 1]
        checks = iter((False, False, False, False, True))
        repaired = hill_climb(graph, original, 2, 10, stop=lambda: next(checks))
        self.assertEqual(repaired, [1, 2, 1, 1])
        self.assertEqual(original, [1, 1, 1, 1])
        self.assertEqual(len(repaired), graph.vertex_count)
        self.assertTrue(all(type(colour) is int and 1 <= colour <= 2 for colour in repaired))
        self.assertLess(graph_io.count_conflicts(graph, repaired), graph_io.count_conflicts(graph, original))
