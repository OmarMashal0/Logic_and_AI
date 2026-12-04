import unittest
from pathlib import Path
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

MAIN = Path(__file__).resolve().parents[1] / "src/main.py"


@unittest.skipIf(AppTest is None, "Install requirements.txt")
class InterfaceTests(unittest.TestCase):
    def app(self):
        return AppTest.from_file(str(MAIN), default_timeout=15).run()

    def run_solver(self, app):
        app.button(key="run_solver").click().run()
        if "job" in app.session_state:
            self.assertTrue(app.session_state["job"].done.wait(5))
            app.run()
        self.assertFalse(app.exception)

    def test_run_validates_and_solves(self):
        app = self.app()
        self.assertFalse(app.button(key="run_solver").disabled)
        self.assertFalse(any(b.label == "Validate graph" for b in app.button))
        self.run_solver(app)
        self.assertTrue(app.session_state["result"].minimum_proved)
        self.assertEqual(app.session_state["result"].colours_used, 3)

    def test_invalid_graph_never_starts_job(self):
        app = self.app()
        app.text_area[0].set_value("1 8").run()
        self.run_solver(app)
        self.assertNotIn("job", app.session_state)
        self.assertNotIn("result", app.session_state)
        self.assertTrue(any("valid vertex labels" in e.value for e in app.error))

    def test_benchmark_and_fixed_target(self):
        app = self.app()
        app.button_group(key="input_source").set_value("Benchmark").run()
        app.selectbox(key="benchmark").set_value("myciel3.col").run()
        app.button_group(key="goal").set_value("Find a colouring with k colours").run()
        app.number_input(key="target_k").set_value(3).run()
        self.run_solver(app)
        self.assertTrue(app.session_state["result"].infeasible)

    def test_numbering_theme_and_reset(self):
        app = self.app()
        app.button_group(key="label_base").set_value(0).run()
        app.text_area[0].set_value("0 1").run()
        self.run_solver(app)
        self.assertEqual(app.session_state["result_graph"].label_base, 0)
        for mode in ("Light", "Dark", "Navy"):
            app.button_group(key="appearance").set_value(mode).run()
            self.assertEqual(app.session_state["result"].colours_used, 2)
        app.text_area[0].set_value("0 2").run()
        self.assertNotIn("result", app.session_state)
        app.button(key="reset_graph").click().run()
        self.assertEqual(app.text_area[0].value, "")

    def test_missing_upload_explained(self):
        app = self.app()
        app.button_group(key="input_source").set_value("Upload DIMACS file").run()
        self.run_solver(app)
        self.assertTrue(any("Choose a .col" in e.value for e in app.error))
