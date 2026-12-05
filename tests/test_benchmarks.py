import json
import hashlib
import unittest
from pathlib import Path
from src.models import SolverSettings
from src.graph_io import parse_dimacs, validate_colouring
from src.backtracking import solve

DATA = Path(__file__).resolve().parents[1] / "data"


class BenchmarkTests(unittest.TestCase):
    def test_report_instances(self):
        for name, n, m, minimum in [("myciel3", 11, 20, 4), ("myciel4", 23, 71, 5), ("queen5_5", 25, 160, 5)]:
            with self.subTest(name=name):
                graph = parse_dimacs((DATA / (name + ".col")).read_bytes(), name).graph
                self.assertEqual((graph.vertex_count, len(graph.edges)), (n, m))
                result = solve(graph, SolverSettings(time_limit_s=10))
                self.assertTrue(result.minimum_proved)
                self.assertEqual(result.colours_used, minimum)
                self.assertTrue(validate_colouring(graph, result.colouring))

    def test_source_checksums(self):
        for source in json.loads((DATA / "sources.json").read_text()):
            raw = (DATA / source["file"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), source["sha256"])
            graph = parse_dimacs(raw).graph
            self.assertEqual((graph.vertex_count, len(graph.edges)), (source["vertices"], source["unique_edges"]))
