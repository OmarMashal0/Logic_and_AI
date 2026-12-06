"""Run solvers in a background thread so Streamlit can poll them."""
from threading import Event, Lock, Thread
from time import perf_counter
from ..backtracking import solve
from ..genetic import run_repeated
from ..memetic import run_repeated as run_memetic
from ..models import Graph, SolverSettings


# Omar Mashal - 260680 | Shared background worker and cancellation event
class SearchJob:
    """One solver job with a shared cancellation event and locked snapshots."""

    def __init__(self, graph: Graph, settings: SolverSettings | dict, *,
                 algorithm="backtracking", runs=1):
        """Accept Backtracking settings or validated GA or MA settings."""
        self.graph, self.settings = graph, settings
        self.algorithm, self.runs = algorithm, runs
        self.done = Event()
        self._cancel = Event()
        self._lock = Lock()
        self._progress = self._result = self._error = None
        self._evolution_history = []
        self._started = None
        self._thread = Thread(target=self._run, daemon=True, name="graph-search")

    def start(self):
        """Start the worker once."""
        self._started = perf_counter()
        self._thread.start()

    def cancel(self):
        """Signal cancellation for the solver's next stop check."""
        self._cancel.set()

    @property
    def stopping(self):
        """Return whether cancellation was requested."""
        return self._cancel.is_set()

    def _on_progress(self, progress):
        """Store only the latest progress update."""
        with self._lock:
            self._progress = progress

    # Eyad - 260727 - GA Part 2 | GA progress in the shared worker
    @property
    def elapsed_s(self):
        """Return elapsed wall time since the worker started."""
        return perf_counter() - self._started if self._started is not None else 0.0

    def _on_evolution_progress(self, run, generation, best_conflicts, row):
        """Store the latest progress and append newly scored history rows.

        Reset the live history when the batch moves to its next run.
        """
        with self._lock:
            if self._progress is None or self._progress[0] != run:
                self._evolution_history.clear()
            self._progress = (run, generation, best_conflicts)
            if row is not None:
                self._evolution_history.append(row)

    def _run(self):
        """Run the configured solver and signal completion on result or error."""
        try:
            # Eyad - 260727 - GA Part 2 | Background execution and repeated runs
            # Hasnaa - 260759 - MA Part 2 | Use the same progress path for MA
            if self.algorithm in ("ga", "ma"):
                seed = self.settings["seed"]
                # Hasnaa - 260759 - MA Part 2 | Dispatch MA batches through the shared worker
                run_batch = run_memetic if self.algorithm == "ma" else run_repeated
                result = run_batch(self.graph, self.settings, range(seed, seed + self.runs),
                                   should_cancel=self._cancel.is_set,
                                   on_progress=self._on_evolution_progress)
            else:
                # Omar Mashal - 260680 | Run Backtracking in the shared worker
                result = solve(self.graph, self.settings, self._on_progress, self._cancel.is_set)
            with self._lock:
                self._result = result
        except Exception as exc:
            with self._lock:
                self._error = str(exc)
        finally:
            self.done.set()

    def snapshot(self):
        """Return progress, result and error under the lock.

        GA and MA progress includes a copy of the active run's history so rendering
        can continue while the worker appends rows.
        """
        with self._lock:
            progress = self._progress
            if self.algorithm in ("ga", "ma") and progress is not None:
                progress = (*progress, self._evolution_history.copy())
            return progress, self._result, self._error
