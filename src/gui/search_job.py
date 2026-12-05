"""Run the solver in a worker without calling Streamlit."""
from threading import Event, Lock, Thread
from ..backtracking import solve
from ..models import Graph, SolverSettings


class SearchJob:
    """One background search with a stop flag."""

    def __init__(self, graph: Graph, settings: SolverSettings):
        """Store inputs and set up the worker."""
        self.graph, self.settings = graph, settings
        self.done = Event()
        self._cancel = Event()
        self._lock = Lock()
        self._progress = self._result = self._error = None
        self._thread = Thread(target=self._run, daemon=True, name="graph-search")

    def start(self):
        """Start the worker once."""
        self._thread.start()

    def cancel(self):
        """Ask the solver to stop."""
        self._cancel.set()

    def _on_progress(self, progress):
        """Store only the latest progress update."""
        with self._lock:
            self._progress = progress

    def _run(self):
        """Run the solver and store the result or error."""
        try:
            result = solve(self.graph, self.settings, self._on_progress, self._cancel.is_set)
            with self._lock:
                self._result = result
        except Exception as exc:
            with self._lock:
                self._error = str(exc)
        finally:
            self.done.set()

    def snapshot(self):
        """Read the progress, result and error under the lock."""
        with self._lock:
            return self._progress, self._result, self._error
