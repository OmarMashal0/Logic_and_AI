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
