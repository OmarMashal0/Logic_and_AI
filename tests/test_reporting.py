import json
import unittest
from dataclasses import replace
from src import reporting
from src.experiments import comparison_groups
from src.models import Graph, SolverSettings
from src.backtracking import solve


class ReportingTests(unittest.TestCase):
    def test_comparison_counts_each_seed_once_but_times_reruns(self):
        graph = Graph(2, ((0, 1),))
        result = solve(graph, SolverSettings(goal="fixed_k", k=2))
        first = replace(result, algorithm="ga", seed=1, elapsed_ms=10)
        rerun = replace(first, elapsed_ms=50)
        failed = replace(first, seed=2, valid=False, conflicts=1,
                         termination_reason="generation_limit", elapsed_ms=30)
        cancelled = replace(first, seed=3, termination_reason="cancelled", elapsed_ms=100)
        minimum = solve(graph, SolverSettings())
        shorter = replace(first, time_limit_s=1)
        higher_target = replace(first, target_k=3)
        groups = list(comparison_groups([minimum, higher_target, first, rerun, failed, cancelled, shorter]))

        self.assertEqual([scenario for scenario, _ in groups], [
            ("fixed_k", 2, 1), ("fixed_k", 2, 30), ("fixed_k", 3, 30), ("minimum", None, 30),
        ])
        row = groups[1][1][0]
        self.assertEqual((row["Runs"], row["Successful"], row["Timed runs"]), (2, 1, 3))
        self.assertEqual(row["Success rate (%)"], 50)
        self.assertEqual(row["Mean time (ms)"], 30)
        self.assertEqual(row["Mean successful time (ms)"], 30)
        self.assertEqual(row["Lowest unsuccessful conflicts"], 1)

    def test_export_original_labels_and_settings(self):
        self.assertTrue(hasattr(reporting, "result_json"), "Result export is missing")
        graph = Graph(2, ((0, 1),), label_base=0)
        result = solve(graph, SolverSettings())
        data = json.loads(reporting.result_json(graph, result))
        self.assertEqual(data["vertices"], [0, 1])
        self.assertEqual(data["assignments"][0], {"vertex": 0, "colour": 1})
        self.assertEqual(data["result"]["time_limit_s"], 30)
        self.assertTrue(data["result"]["minimum_proved"])

    def test_summary_does_not_count_cutoffs_as_success(self):
        self.assertTrue(hasattr(reporting, "summarize_results"), "Result summary is missing")
        graph = Graph(3, ((0, 1), (1, 2), (0, 2)))
        done = solve(graph, SolverSettings())
        cutoff = solve(graph, SolverSettings(max_calls=1))
        summary = reporting.summarize_results([done, cutoff])
        self.assertEqual(summary["successes"], 1)
        self.assertEqual(summary["success_rate_percent"], 50)
        self.assertTrue(cutoff.valid)
        self.assertFalse(cutoff.minimum_proved)
        self.assertEqual(reporting.summarize_results([])["success_rate_percent"], 0)
