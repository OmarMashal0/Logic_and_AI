import unittest
from src.models import Graph
from src import graph_io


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
