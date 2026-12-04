import unittest
from pathlib import Path
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

MAIN = Path(__file__).resolve().parents[1] / "src" / "main.py"


@unittest.skipIf(AppTest is None, "Install requirements.txt for interface checks")
class InterfaceTests(unittest.TestCase):
    def test_input_controls_and_validation(self):
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        self.assertFalse(app.exception)
        self.assertTrue(any(x.label == "Vertex count" for x in app.number_input), "Graph controls are missing")
        app.button(key="validate_graph").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Graph valid" in x.value for x in app.success))

    def test_invalid_input_is_explained(self):
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        self.assertTrue(len(app.text_area), "Edge input is missing")
        app.text_area[0].set_value("1 8")
        app.button(key="validate_graph").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("valid vertex labels" in x.value for x in app.error))


    def test_solve_reset_and_stale_result(self):
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        app.button(key="validate_graph").click().run()
        app.button(key="run_solver").click().run()
        if "job" in app.session_state:
            app.session_state["job"].done.wait(3)
            app.run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Minimum proved: 3" in x.value for x in app.success))
        self.assertEqual(app.session_state["result"].colours_used, 3)
        app.text_area[0].set_value("1 2").run()
        self.assertNotIn("result", app.session_state)
        self.assertNotIn("parsed_graph", app.session_state)
        app.button(key="reset_graph").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.text_area[0].value, "")

    def test_fixed_target_and_benchmark(self):
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        app.radio(key="input_source").set_value("Benchmark").run()
        app.selectbox(key="benchmark").set_value("myciel3.col").run()
        app.button(key="validate_graph").click().run()
        app.radio(key="goal").set_value("Find a colouring with k colours").run()
        app.number_input(key="target_k").set_value(3).run()
        app.button(key="run_solver").click().run()
        if "job" in app.session_state:
            app.session_state["job"].done.wait(3)
            app.run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state["result"].infeasible)
        self.assertTrue(any("cannot be coloured" in x.value for x in app.warning))


    def test_completion_publishes_result_before_render(self):
        from types import SimpleNamespace
        from src.backtracking import solve
        from src.models import Graph, SolverSettings
        graph = Graph(3, ((0, 1), (1, 2), (0, 2)))
        result = solve(graph, SolverSettings())
        published = []
        def completed():
            published.append(True)
            return True
        # Reproduce publication between an earlier snapshot and the done check.
        job = SimpleNamespace(graph=graph, done=SimpleNamespace(is_set=completed),
                              snapshot=lambda: (None, result if published else None, None))
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        app.session_state["job"] = job
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["result"].colours_used, 3)


    def test_graph_panel_exists_before_input(self):
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        self.assertTrue(any(x.value == "Graph Colouring Solver" for x in app.subheader))
        self.assertTrue(any(x.value == "Graph view" for x in app.subheader))
        self.assertTrue(any("The graph will appear here" in x.value for x in app.caption))


    def test_compact_controls_and_graph_panel(self):
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        self.assertFalse(app.sidebar.number_input)
        self.assertTrue(any(x.label == "Vertex count" for x in app.number_input))
        self.assertTrue(any(x.label == "Goal" for x in app.radio))
        self.assertFalse(app.get("popover"))
        self.assertTrue(any(x.label.startswith("Recursive call limit") for x in app.number_input))
        self.assertTrue(any(x.value == "Graph view" for x in app.subheader))


    def test_navy_default_and_theme_change_keeps_graph(self):
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        self.assertEqual(app.get("button_group")[0].value, "Navy")
        app.button(key="validate_graph").click().run()
        graph = app.session_state["parsed_graph"].graph
        for mode in ("Light", "Dark", "Navy"):
            app.get("button_group")[0].set_value(mode).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["parsed_graph"].graph, graph)


    def test_grid_layer_and_edge_help_are_present(self):
        app = AppTest.from_file(str(MAIN), default_timeout=15).run()
        self.assertTrue(any('class="graph-grid"' in x.proto.body for x in app.get("html")))
        self.assertTrue(any("One undirected edge per line" in x.value for x in app.caption))
