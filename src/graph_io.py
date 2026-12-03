"""Input boundaries and independent colouring checks, without GUI dependencies."""
from dataclasses import dataclass
from .models import Graph

MAX_INPUT_BYTES = 8 * 1024 * 1024


@dataclass(frozen=True)
class ParsedGraph:
    """Validated graph plus the number of reversed/duplicate input edges ignored."""
    graph: Graph
    duplicates_ignored: int = 0


def _text(value: str | bytes) -> str:
    """Bound upload size and accept UTF-8 (including a byte-order mark)."""
    if not isinstance(value, (str, bytes)):
        raise ValueError("Graph input must be text or UTF-8 bytes.")
    if len(value.encode("utf-8") if isinstance(value, str) else value) > MAX_INPUT_BYTES:
        raise ValueError("Graph input exceeds the 8 MiB limit.")
    try:
        return value.decode("utf-8-sig") if isinstance(value, bytes) else value.lstrip("\ufeff")
    except UnicodeDecodeError as exc:
        raise ValueError("Graph file must use UTF-8 text.") from exc


def _edge(parts: list[str], n: int, base: int, line: int) -> tuple[int, int]:
    """Validate an input edge and translate it to canonical internal labels."""
    if len(parts) != 2:
        raise ValueError(f"Line {line}: enter exactly two integer endpoints.")
    try:
        u, v = (int(p) for p in parts)
    except ValueError as exc:
        raise ValueError(f"Line {line}: endpoints must be integers.") from exc
    if not (base <= u < n + base and base <= v < n + base):
        raise ValueError(f"Line {line}: valid vertex labels are {base} to {n + base - 1}.")
    if u == v:
        raise ValueError(f"Line {line}: self-loops are not allowed.")
    return min(u, v) - base, max(u, v) - base


def parse_manual(vertex_count: int, edge_text: str, label_base: int = 1) -> ParsedGraph:
    """Read two whitespace-separated endpoints per line; retain isolated vertices."""
    Graph(vertex_count, label_base=label_base)
    edges = set()
    duplicates = 0
    for line, text in enumerate(_text(edge_text).splitlines(), 1):
        if not text.strip():
            continue
        edge = _edge(text.split(), vertex_count, label_base, line)
        if edge in edges:
            duplicates += 1
        edges.add(edge)
    return ParsedGraph(Graph(vertex_count, tuple(edges), label_base), duplicates)


def parse_dimacs(value: str | bytes, source_name: str = "Uploaded graph") -> ParsedGraph:
    """Load DIMACS p edge / e records; accept declared unique counts or legacy record counts."""
    n = declared = None
    edges = set()
    duplicates = records = 0
    for line, text in enumerate(_text(value).splitlines(), 1):
        parts = text.split()
        if not parts or parts[0] == "c":
            continue
        if parts[0] == "p":
            if n is not None or len(parts) != 4 or parts[1] != "edge":
                raise ValueError(f"Line {line}: expected one 'p edge n m' header.")
            try:
                n, declared = int(parts[2]), int(parts[3])
            except ValueError as exc:
                raise ValueError(f"Line {line}: header counts must be integers.") from exc
            Graph(n)
            if declared < 0 or declared > n * (n - 1):
                raise ValueError(f"Line {line}: invalid edge count for a simple graph.")
        elif parts[0] == "e":
            if n is None:
                raise ValueError(f"Line {line}: the header must precede edges.")
            edge = _edge(parts[1:], n, 1, line)
            records += 1
            duplicates += edge in edges
            edges.add(edge)
        else:
            raise ValueError(f"Line {line}: unknown DIMACS record '{parts[0]}'.")
    if n is None:
        raise ValueError("Missing 'p edge n m' header.")
    if declared not in (len(edges), records):
        raise ValueError(f"Header declares {declared} edges but found {len(edges)} unique edges and {records} records ({duplicates} duplicates).")
    return ParsedGraph(Graph(n, tuple(edges), 1, source_name), duplicates)


def to_dimacs(graph: Graph) -> str:
    """Export with DIMACS one-based endpoints regardless of displayed labels."""
    lines = [f"p edge {graph.vertex_count} {len(graph.edges)}"]
    lines.extend(f"e {u + 1} {v + 1}" for u, v in graph.edges)
    return "\n".join(lines) + "\n"


def count_conflicts(graph: Graph, colouring: tuple[int, ...] | list[int]) -> int:
    """Count each same-colour edge once; reject incomplete or malformed assignments."""
    if len(colouring) != graph.vertex_count or any(type(c) is not int or c < 1 for c in colouring):
        raise ValueError("A complete colouring requires one positive integer colour per vertex.")
    return sum(colouring[u] == colouring[v] for u, v in graph.edges)


def validate_colouring(graph: Graph, colouring, k: int | None = None) -> bool:
    """Check a solution independently of any solver; return False for invalid data."""
    if not isinstance(colouring, (tuple, list)):
        return False
    if k is not None and (type(k) is not int or k < 1):
        return False
    try:
        if count_conflicts(graph, colouring) != 0:
            return False
    except ValueError:
        return False
    return k is None or all(c <= k for c in colouring)
