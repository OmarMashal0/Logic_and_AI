"""Export results and summarize completed runs."""
import csv
import io
import json
from dataclasses import asdict
from statistics import mean, median, stdev
from .models import Graph, SolverResult


# Omar Mashal - 260680 | Shared success criteria
def is_success(result: SolverResult) -> bool:
    """Check whether the requested goal was completed."""
    return (result.valid and result.termination_reason == "solution_found"
            and (result.goal != "minimum" or result.minimum_proved))


# Nada - 256484 - GA Part 1 | Lowest unsuccessful conflict calculation
def lowest_unsuccessful_conflicts(results):
    """Return the lowest conflict count among comparable unsuccessful runs.

    Ignore unavailable counts and return None if no eligible count exists.
    """
    lowest = None
    for result in results:
        if is_success(result) or result.conflicts is None:
            continue
        if lowest is None or result.conflicts < lowest:
            lowest = result.conflicts
    return lowest


# Omar Mashal - 260680 | Shared run summaries and exports
def summarize_results(results: list[SolverResult]) -> dict:
    """Summarize runs. Runtime statistics include successful runs only."""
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
    """Export the graph, settings and result as JSON."""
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
    """Export one result row as CSV."""
    row = {"graph": graph.source_name, "vertices": graph.vertex_count,
           "edges": len(graph.edges), "label_base": graph.label_base, **asdict(result)}
    row.pop("colouring")
    row["targets_tested"] = " ".join(map(str, result.targets_tested))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(row))
    writer.writeheader()
    writer.writerow(row)
    return output.getvalue()
