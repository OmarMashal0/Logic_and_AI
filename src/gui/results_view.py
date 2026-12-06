"""Render GA run summaries and charts from recorded solver history."""

import streamlit as st

from ..reporting import is_success
from .theme import DEFAULT_THEME, get_palette


# Nada - 256484 - GA Part 1 | Ongoing fitness and diversity chart maintenance
def _render_history_chart(history, fields, label, height, *, solution_generation=None):
    """Plot the requested history fields with the current workspace palette.

    A solution from a partially scored population is a separate point with
    no fitness statistics or diversity attached.
    """
    palette = get_palette(st.session_state.get("appearance", DEFAULT_THEME))
    colours = [palette["accent"], "#D77D53", "#479C7B"]
    values = history
    if solution_generation is not None:
        solution_field = "Zero-conflict solution"
        values = [{**row, solution_field: None} for row in history]
        values.append({"generation": solution_generation, solution_field: 0})
        colours = [*colours[:len(fields)], palette["text"]]
        fields = [*fields, solution_field]
    show_points = len(history) <= 100
    integer_ticks = {"format": "d", "tickMinStep": 1}
    spec = {
        "data": {"values": values},
        "transform": [{"fold": fields, "as": ["series", "value"]}],
        "mark": {"type": "line", "point": show_points},
        "height": height,
        "encoding": {
            "x": {"field": "generation", "type": "quantitative", "title": "Generation",
                  "axis": integer_ticks},
            "y": {"field": "value", "type": "quantitative", "title": label,
                  **({"axis": integer_ticks} if label == "Conflicts" else {})},
            "color": {"field": "series", "type": "nominal", "title": None,
                      "scale": {"domain": fields, "range": colours[:len(fields)]},
                      "legend": {} if len(fields) > 1 or solution_generation is not None else None},
            "tooltip": [{"field": "generation", "type": "quantitative", "title": "Generation", "format": "d"},
                        {"field": "series", "type": "nominal", "title": "Statistic"},
                        {"field": "value", "type": "quantitative", "title": label}],
        },
        "config": {
            "background": palette["background"],
            "axis": {"labelColor": palette["text"], "titleColor": palette["text"],
                     "gridColor": palette["surface"], "domainColor": palette["border"]},
            "legend": {"labelColor": palette["text"]},
        },
    }
    if solution_generation is not None:
        spec["transform"].append({"filter": {"field": "value", "valid": True}})
        if not show_points:
            spec["layer"] = [
                {"mark": spec.pop("mark")},
                {"transform": [{"filter": {"field": "series", "equal": solution_field}}],
                 "mark": {"type": "point", "filled": True}},
            ]
    st.vega_lite_chart(spec=spec, theme=None, width="stretch")


def render_ga_history(history, *, solution_generation=None):
    """Show the latest complete statistics and the live or final charts."""
    if history:
        latest = history[-1]
        st.caption(f"Generation {latest['generation']} · Best {latest['best']} · "
                   f"Worst {latest['worst']} · Average {latest['average']:.2f}")
    if solution_generation is not None:
        st.caption(f"Zero conflicts found in generation {solution_generation} before its population was fully scored.")
    st.markdown("**Fitness (edge conflicts)**")
    _render_history_chart(history, ["best", "worst", "average"] if history else [],
                          "Conflicts", 220, solution_generation=solution_generation)
    if history:
        st.markdown("**Population diversity**")
        _render_history_chart(history, ["diversity"], "Distinct fraction", 180)


# Eyad - 260727 - GA Part 2 | Per-run summaries
def render_ga_results(batch, requested_runs):
    """Show the batch summary and return the result for the graph panel.

    Chart a zero-conflict run when available. Otherwise use the run with the
    lowest recorded generation score. With no chart data, return the best
    available partial-run colouring.
    """
    results, histories, lowest = batch
    reasons = {"solution_found": "Solution found", "generation_limit": "Generation limit",
               "time_limit": "Time limit", "cancelled": "Cancelled"}
    successes = sum(is_success(result) for result in results)
    st.caption(f"Runs returned {len(results)}/{requested_runs} · Successful runs {successes}")
    if len(results) < requested_runs or any(r.termination_reason == "cancelled" for r in results):
        st.warning("Batch cancelled.")
    # Nada - 256484 - GA Part 1 | Ongoing maintenance of the lowest-conflict display
    st.write("Lowest conflicts across unsuccessful runs:", lowest if lowest is not None else "Unavailable")
    for index, result in enumerate(results, start=1):
        reason = reasons.get(result.termination_reason, result.termination_reason)
        conflicts = result.conflicts if result.conflicts is not None else "Unavailable"
        st.write(f"Run {index} · Seed {result.seed} · {reason} · "
                 f"{result.generations_completed} generations completed · {result.elapsed_ms:.3f} ms · "
                 f"Conflicts: {conflicts}")

    chart_runs = [index for index, history in enumerate(histories)
                  if history or results[index].conflicts == 0]
    if not chart_runs:
        st.caption("No fully scored generation or zero-conflict solution to chart.")
        return min(
            (result for result in results if result.colouring is not None and result.conflicts is not None),
            key=lambda result: result.conflicts, default=None,
        )
    best_run = min(chart_runs, key=lambda index: 0 if results[index].conflicts == 0
                   else min(row["best"] for row in histories[index]))
    history = histories[best_run]
    solution_generation = None
    if results[best_run].conflicts == 0 and (not history or history[-1]["best"] != 0):
        # History stops at the last fully scored population.
        solution_generation = history[-1]["generation"] + 1 if history else 0
    st.caption(f"Charts for run {best_run + 1} · Seed {results[best_run].seed}")
    render_ga_history(history, solution_generation=solution_generation)
    return results[best_run]
