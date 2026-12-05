import json
import subprocess
import sys
import unittest


class CliTests(unittest.TestCase):
    def test_example_file(self):
        run = subprocess.run([sys.executable, "-m", "src.cli", "--file", "data/example.col"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(run.stdout.strip(), "CLI did not produce a result")
        data = json.loads(run.stdout)
        self.assertEqual(data["result"]["colours_used"], 3)
        self.assertTrue(data["result"]["minimum_proved"])

    def test_bad_input(self):
        run = subprocess.run([sys.executable, "-m", "src.cli", "--vertices", "3", "--edges", "1 4"],
                             capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("valid vertex labels", run.stderr)
