"""Shared result export and success-rate calculation; no repeated-run controller."""
import csv
import io
import json
from dataclasses import asdict
from statistics import mean, median, stdev
from .models import Graph, SolverResult


def is_success(result: SolverResult) -> bool:
    """Success means the requested goal completed, not just a retained incumbent."""
    return (result.valid and result.termination_reason == "solution_found"
            and (result.goal != "minimum" or result.minimum_proved))


def summarize_results(results: list[SolverResult]) -> dict:
    """Summarize supplied runs; runtime statistics use successful runs only.

    The caller owns repeated execution and ensuring comparable settings/instances.
    Deterministic backtracking repeats measure timing variability, not randomness.
    """
    times = [r.elapsed_ms for r in results if is_success(r)]
    return {
        "runs": len(results), "successes": len(times),
        "success_rate_percent": 100 * len(times) / len(results) if results else 0.0,
        "successful_runtime_ms": {
            "mean": mean(times) if times else None,
            "median": median(times) if times else None,
            "standard_deviation": stdev(times) if len(times) > 1 else (0.0 if times else None),
            "best": min(times) if times else None,
            "worst": max(times) if times else None,
        },
    }


def result_json(graph: Graph, result: SolverResult) -> str:
    """Export settings, proof status, graph and original display-label assignments."""
    assignments = None if result.colouring is None else [
        {"vertex": v, "colour": c} for v, c in zip(graph.display_labels, result.colouring)
    ]
    return json.dumps({
        "schema_version": 1, "graph_name": graph.source_name,
        "label_base": graph.label_base, "vertices": graph.display_labels,
        "edges": [(u + graph.label_base, v + graph.label_base) for u, v in graph.edges],
        "colour_convention": "1..k; 0 means uncoloured in progress only",
        "result": asdict(result), "assignments": assignments,
    }, indent=2, allow_nan=False)


def result_csv(graph: Graph, result: SolverResult) -> str:
    """Export one labelled result row with explicit measurement units."""
    row = {"graph": graph.source_name, "vertices": graph.vertex_count,
           "edges": len(graph.edges), "label_base": graph.label_base, **asdict(result)}
    row.pop("colouring")
    row["targets_tested"] = " ".join(map(str, result.targets_tested))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(row))
    writer.writeheader()
    writer.writerow(row)
    return output.getvalue()
