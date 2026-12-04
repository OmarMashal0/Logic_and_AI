"""Single-run bridge for a responsive UI; workers never call Streamlit."""
from threading import Event, Lock, Thread
from ..backtracking import solve
from ..models import Graph, SolverSettings


class SearchJob:
    """One exact-search job, with bounded progress storage and cooperative stop."""

    def __init__(self, graph: Graph, settings: SolverSettings):
        """Capture immutable inputs and allocate session-owned synchronization."""
        self.graph, self.settings = graph, settings
        self.done = Event()
        self._cancel = Event()
        self._lock = Lock()
        self._progress = self._result = self._error = None
        self._thread = Thread(target=self._run, daemon=True, name="graph-search")

    def start(self):
        """Start once; another start is rejected by Python's thread contract."""
        self._thread.start()

    def cancel(self):
        """Request cooperative cancellation at the next solver check."""
        self._cancel.set()

    def _on_progress(self, progress):
        """Keep only the latest immutable snapshot, never an unbounded event queue."""
        with self._lock:
            self._progress = progress

    def _run(self):
        """Capture errors for the UI and always signal completion."""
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
        """Read a consistent progress/result/error triple without touching UI state."""
        with self._lock:
            return self._progress, self._result, self._error
