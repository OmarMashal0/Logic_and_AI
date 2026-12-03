import json
import unittest
from src import reporting
from src.models import Graph, SolverSettings
from src.backtracking import solve


class ReportingTests(unittest.TestCase):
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
