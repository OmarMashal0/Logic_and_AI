import unittest
from src.gui import search_job
from src.models import Graph, SolverSettings


class JobTests(unittest.TestCase):
    def test_job_returns_result_without_gui(self):
        self.assertTrue(hasattr(search_job, "SearchJob"), "Background job is missing")
        job = search_job.SearchJob(Graph(3, ((0, 1), (1, 2), (0, 2))), SolverSettings())
        job.start()
        self.assertTrue(job.done.wait(2))
        progress, result, error = job.snapshot()
        self.assertIsNone(error)
        self.assertTrue(result.minimum_proved)
        self.assertEqual(progress.colouring, result.colouring)

    def test_pre_cancelled_job(self):
        self.assertTrue(hasattr(search_job, "SearchJob"), "Background job is missing")
        job = search_job.SearchJob(Graph(3), SolverSettings())
        job.cancel()
        job.start()
        self.assertTrue(job.done.wait(2))
        self.assertEqual(job.snapshot()[1].termination_reason, "cancelled")
