import unittest
from threading import Event
from src.gui import search_job
from src.memetic import run_repeated
from src.models import Graph, SolverSettings


class JobTests(unittest.TestCase):
    def test_cancelled_batch_does_not_start_the_next_seed(self):
        graph = Graph(3, ((0, 1), (1, 2), (0, 2)))
        settings = dict(k=2, population_size=3, greedy_count=0, selection_method="tournament",
                        tournament_size=2, crossover_rate=0.8, mutation_rate=0.05,
                        max_generations=3, time_limit_s=30.0, seed=42, repair_iterations=1)
        stop = Event()
        visited_seeds = []

        def seeds():
            for seed in (42, 43):
                visited_seeds.append(seed)
                yield seed

        def progress(run, generation, best_conflicts, row):
            if generation == 1:
                stop.set()

        results, histories, _ = run_repeated(graph, settings, seeds(),
                                             should_cancel=stop.is_set, on_progress=progress)
        self.assertEqual(visited_seeds, [42])
        self.assertEqual([result.termination_reason for result in results], ["cancelled"])
        self.assertEqual(len(histories), 1)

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


    def test_stop_active_job(self):
        from pathlib import Path
        from src.graph_io import parse_dimacs
        graph = parse_dimacs((Path(__file__).resolve().parents[1] / "data/DSJC250.5.col").read_bytes()).graph
        job = search_job.SearchJob(graph, SolverSettings(time_limit_s=10))
        job.start()
        job.cancel()
        self.assertTrue(job.done.wait(1))
        self.assertEqual(job.snapshot()[1].termination_reason, "cancelled")
