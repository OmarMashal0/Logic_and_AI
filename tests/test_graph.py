import unittest
from src import models


class GraphTests(unittest.TestCase):
    def test_graph_contract(self):
        self.assertTrue(hasattr(models, "Graph"), "Graph contract is missing")
        graph = models.Graph(4, ((1, 0), (0, 1), (1, 2)), label_base=1)
        self.assertEqual(graph.edges, ((0, 1), (1, 2)))
        self.assertEqual(graph.adjacency, ((1,), (0, 2), (1,), ()))
        self.assertEqual(graph.display_labels, (1, 2, 3, 4))

    def test_graph_rejects_invalid_edges(self):
        self.assertTrue(hasattr(models, "Graph"), "Graph contract is missing")
        for args in [(0, ()), (3, ((1, 1),)), (3, ((0, 3),)), (3, ((True, 2),))]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                models.Graph(*args)

    def test_settings_validate(self):
        self.assertTrue(hasattr(models, "SolverSettings"), "Settings contract is missing")
        self.assertEqual(models.SolverSettings().goal, "minimum")
        for kwargs in [{"goal": "bad"}, {"goal": "fixed_k"}, {"time_limit_s": 0},
                       {"time_limit_s": float("nan")}, {"k": True}, {"max_calls": -1}]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                models.SolverSettings(**kwargs)
