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


class LimitTests(unittest.TestCase):
    def test_call_limit_is_not_infeasibility(self):
        result = backtracking.solve(TRIANGLE, SolverSettings(goal="fixed_k", k=2, max_calls=1))
        self.assertEqual(result.termination_reason, "call_limit")
        self.assertFalse(result.infeasible)
        self.assertIsNone(result.colouring)

    def test_cancel_before_search(self):
        result = backtracking.solve(TRIANGLE, SolverSettings(), should_cancel=lambda: True)
        self.assertEqual(result.termination_reason, "cancelled")
        self.assertFalse(result.minimum_proved)
        self.assertFalse(result.infeasible)
        self.assertEqual(result.recursive_calls, 0)

    def test_timeout_is_not_failure(self):
        result = backtracking.solve(TRIANGLE, SolverSettings(time_limit_s=1e-12))
        self.assertEqual(result.termination_reason, "time_limit")
        self.assertFalse(result.infeasible)
        self.assertFalse(result.minimum_proved)

    def test_budget_is_shared_between_targets(self):
        result = backtracking.solve(TRIANGLE, SolverSettings(max_calls=3))
        self.assertEqual(result.termination_reason, "call_limit")
        self.assertEqual(result.recursive_calls, 3)
        self.assertFalse(result.minimum_proved)

    def test_progress_is_immutable_and_final(self):
        snapshots = []
        result = backtracking.solve(TRIANGLE, SolverSettings(), progress_callback=snapshots.append)
        self.assertGreaterEqual(len(snapshots), 2)
        self.assertIsInstance(snapshots[0].colouring, tuple)
        self.assertEqual(snapshots[-1].colouring, result.colouring)
        self.assertEqual(snapshots[-1].recursive_calls, result.recursive_calls)


class InterruptionTests(unittest.TestCase):
    def test_cutoff_keeps_valid_upper_bound(self):
        result = backtracking.solve(TRIANGLE, SolverSettings(max_calls=1))
        self.assertTrue(validate_colouring(TRIANGLE, result.colouring))
        self.assertFalse(result.minimum_proved)
        self.assertFalse(result.infeasible)
        self.assertEqual(result.termination_reason, "call_limit")

    def test_deadline_on_large_graph(self):
        import time
        graph = Graph(35, tuple(itertools.combinations(range(35), 2)))
        started = time.monotonic()
        result = backtracking.solve(graph, SolverSettings(time_limit_s=0.001))
        self.assertLess(time.monotonic() - started, 0.5)
        if result.termination_reason == "time_limit":
            self.assertFalse(result.minimum_proved)
            self.assertFalse(result.infeasible)

    def test_cancel_during_search(self):
        calls = []
        def on_progress(progress):
            calls.append(progress)
        result = backtracking.solve(TRIANGLE, SolverSettings(), on_progress, lambda: bool(calls))
        self.assertEqual(result.termination_reason, "cancelled")
        self.assertFalse(result.minimum_proved)
        self.assertTrue(result.valid)

    def test_long_assignment_and_unchanged_inputs(self):
        graph = Graph(800)
        original = graph.edges, graph.adjacency
        result = backtracking.solve(graph, SolverSettings(goal="fixed_k", k=1))
        self.assertTrue(result.valid)
        self.assertEqual(result.colours_used, 1)
        self.assertEqual((graph.edges, graph.adjacency), original)


class FallbackTests(unittest.TestCase):
    def test_stopped_minimum_search_keeps_a_greedy_colouring(self):
        # A 40-vertex cycle needs only 2 colours. Stopped after one call, the
        # search has nothing better than its fallback, which must be greedy
        # (2 or 3 colours), not one colour per vertex.
        cycle = Graph(40, tuple((i, (i + 1) % 40) for i in range(40)))
        result = backtracking.solve(cycle, SolverSettings(max_calls=1))
        self.assertEqual(result.termination_reason, "call_limit")
        self.assertFalse(result.minimum_proved)
        self.assertTrue(validate_colouring(cycle, result.colouring))
        self.assertLessEqual(result.colours_used, 3)
        self.assertEqual(result.upper_bound, result.colours_used)
