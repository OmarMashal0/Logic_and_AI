"""Immutable shared contracts. Vertices use 0..n-1; colours use 1..k."""
from dataclasses import dataclass, field
from math import isfinite
from typing import Callable

MAX_VERTICES = 800


@dataclass(frozen=True)
class Graph:
    """Simple undirected graph; isolated vertices are retained by vertex_count."""
    vertex_count: int
    edges: tuple[tuple[int, int], ...] = ()
    label_base: int = 1
    source_name: str = "Manual graph"
    adjacency: tuple[tuple[int, ...], ...] = field(init=False, repr=False)

    def __post_init__(self):
        """Validate, normalize undirected edges and build immutable adjacency."""
        if type(self.vertex_count) is not int or not 1 <= self.vertex_count <= MAX_VERTICES:
            raise ValueError(f"Vertex count must be an integer from 1 to {MAX_VERTICES}.")
        if type(self.label_base) is not int or self.label_base not in (0, 1):
            raise ValueError("Labels must start at 0 or 1.")
        unique = set()
        for edge in self.edges:
            if len(edge) != 2 or any(type(v) is not int for v in edge):
                raise ValueError("Each edge must contain two integer vertices.")
            u, v = edge
            if not (0 <= u < self.vertex_count and 0 <= v < self.vertex_count):
                raise ValueError("Edge endpoint outside the graph.")
            if u == v:
                raise ValueError("Self-loops are not allowed.")
            unique.add((min(u, v), max(u, v)))
        edges = tuple(sorted(unique))
        neighbours = [set() for _ in range(self.vertex_count)]
        for u, v in edges:
            neighbours[u].add(v)
            neighbours[v].add(u)
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "adjacency", tuple(tuple(sorted(n)) for n in neighbours))

    @property
    def display_labels(self) -> tuple[int, ...]:
        """Return the labels shown to the user, including isolated vertices."""
        return tuple(range(self.label_base, self.vertex_count + self.label_base))


@dataclass(frozen=True)
class SolverSettings:
    """Exact-search settings; one time and call budget covers the whole run."""
    goal: str = "minimum"
    k: int | None = None
    time_limit_s: float = 30.0
    max_calls: int | None = None

    def __post_init__(self):
        """Reject ambiguous goals, invalid targets and unbounded/invalid budgets."""
        if self.goal not in ("minimum", "fixed_k"):
            raise ValueError("Goal must be minimum or fixed_k.")
        if self.k is not None and (type(self.k) is not int or self.k < 1):
            raise ValueError("Colour target must be a positive integer.")
        if self.goal == "fixed_k" and self.k is None:
            raise ValueError("Fixed-colour search requires a colour target.")
        if self.goal == "minimum" and self.k is not None:
            raise ValueError("Minimum search chooses its own colour targets.")
        if isinstance(self.time_limit_s, bool) or not isinstance(self.time_limit_s, (int, float)) or not isfinite(self.time_limit_s) or self.time_limit_s <= 0:
            raise ValueError("Time limit must be positive, finite seconds.")
        if self.max_calls is not None and (type(self.max_calls) is not int or self.max_calls < 1):
            raise ValueError("Call limit must be a positive integer or None.")


@dataclass(frozen=True)
class Progress:
    """Snapshot safe to pass to a GUI; no mutable search arrays are exposed."""
    elapsed_ms: float
    recursive_calls: int
    target_k: int
    assigned_vertices: int
    colouring: tuple[int, ...]
    algorithm: str = "backtracking"
    generations_completed: int = 0
    best_conflicts: int | None = None


@dataclass(frozen=True)
class SolverResult:
    """Common result envelope for exact and future evolutionary solvers.

    An absent complete assignment has no conflict count or colour count.
    Only exact exhaustive evidence may set minimum_proved or infeasible.
    """
    algorithm: str
    goal: str
    target_k: int | None
    colouring: tuple[int, ...] | None
    valid: bool
    colours_used: int | None
    conflicts: int | None
    elapsed_ms: float
    recursive_calls: int
    assignments: int
    backtracks: int
    termination_reason: str
    minimum_proved: bool = False
    infeasible: bool = False
    lower_bound: int | None = None
    upper_bound: int | None = None
    targets_tested: tuple[int, ...] = ()
    time_limit_s: float = 30.0
    max_calls: int | None = None
    generations_completed: int = 0
    seed: int | None = None
    parameters: tuple[tuple[str, int | float | str], ...] = ()


ProgressCallback = Callable[[Progress], None]
CancellationCheck = Callable[[], bool]
