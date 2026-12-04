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
