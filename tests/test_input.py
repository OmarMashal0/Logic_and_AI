import unittest
from src import graph_io


class InputTests(unittest.TestCase):
    def test_manual_labels_duplicates_and_isolates(self):
        self.assertTrue(hasattr(graph_io, "parse_manual"), "Manual parser is missing")
        parsed = graph_io.parse_manual(4, "1 2\n2 1\n\n2 3", 1)
        self.assertEqual(parsed.graph.edges, ((0, 1), (1, 2)))
        self.assertEqual(parsed.duplicates_ignored, 1)
        self.assertEqual(parsed.graph.adjacency[3], ())
        self.assertEqual(graph_io.parse_manual(4, "0 1\n1 2", 0).graph.edges, parsed.graph.edges)

    def test_manual_errors_identify_line(self):
        self.assertTrue(hasattr(graph_io, "parse_manual"), "Manual parser is missing")
        for text in ["1 1", "1 5", "a 2", "1,2", "1 2 3"]:
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "Line 1"):
                graph_io.parse_manual(4, text)
        self.assertEqual(graph_io.parse_manual(3, "").graph.edges, ())


class DimacsTests(unittest.TestCase):
    def test_dimacs_round_trip(self):
        self.assertTrue(hasattr(graph_io, "parse_dimacs"), "DIMACS loader is missing")
        parsed = graph_io.parse_dimacs(b"c example\np edge 4 2\ne 1 2\ne 2 3", "sample.col")
        self.assertEqual(parsed.graph.source_name, "sample.col")
        self.assertEqual(parsed.graph.edges, ((0, 1), (1, 2)))
        self.assertEqual(graph_io.parse_dimacs(graph_io.to_dimacs(parsed.graph)).graph.edges, parsed.graph.edges)

    def test_dimacs_rejects_bad_counts_and_records(self):
        self.assertTrue(hasattr(graph_io, "parse_dimacs"), "DIMACS loader is missing")
        for text in ["e 1 2", "p edge 3 2\ne 1 2", 
                     "p edge 3 1\ne 1 4", "p edge 3 0\np edge 3 0", "p edge 3 0\nx 1 2"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                graph_io.parse_dimacs(text)
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            graph_io.parse_dimacs(b"\xff")


class LegacyDimacsTests(unittest.TestCase):
    def test_header_may_count_directed_records(self):
        parsed = graph_io.parse_dimacs("p edge 2 2\ne 1 2\ne 2 1")
        self.assertEqual(parsed.graph.edges, ((0, 1),))
        self.assertEqual(parsed.duplicates_ignored, 1)

    def test_header_may_say_col(self):
        # Some published benchmark files write "p col" instead of "p edge".
        parsed = graph_io.parse_dimacs("c comment\np col 3 2\ne 1 2\ne 2 3")
        self.assertEqual(parsed.graph.edges, ((0, 1), (1, 2)))
