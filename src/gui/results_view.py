"""Render evolutionary run summaries, charts and solver comparisons."""

from collections import Counter
from html import escape

import streamlit as st

from ..experiments import comparison_groups
from ..reporting import is_success
from .theme import DEFAULT_THEME, get_palette


# Eyad - 260727 - GA Part 2 | Fitness and diversity charts
def _render_history_chart(history, fields, label, height, *, solution_generation=None):
    """Plot the requested history fields with the current workspace palette.

    A solution from a partially scored population is a separate point with
    no fitness statistics or diversity attached.
    """
    palette = get_palette(st.session_state.get("appearance", DEFAULT_THEME))
    colours = [palette["accent"], palette["error"], palette["muted"]]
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


# Eyad - 260727 - GA Part 2 | Live chart updates
def render_evolution_history(history, *, solution_generation=None):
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
def render_evolution_results(batch, requested_runs):
    """Show the batch summary and return the result for the graph panel.

    Chart a zero-conflict run when available. Otherwise use the run with the
    lowest recorded generation score. With no chart data, return the best
    available partial-run colouring.
    """
    results, histories, lowest = batch
    reasons = {"solution_found": "Solution found", "generation_limit": "Generation limit",
               "time_limit": "Time limit", "cancelled": "Cancelled"}
    successes = sum(is_success(result) for result in results)
    if len(results) < requested_runs or any(r.termination_reason == "cancelled" for r in results):
        st.warning(f"Batch cancelled: {len(results)} of {requested_runs} runs returned.")
    elif successes:
        st.success(f"{successes} of {len(results)} runs found a zero-conflict colouring.")
    else:
        st.warning("No run found a zero-conflict colouring. This does not prove that k colours are impossible.")
    # Eyad - 260727 - GA Part 2 | Lowest-conflict display
    if successes < len(results):
        st.caption(f"Lowest conflicts across unsuccessful runs: {lowest if lowest is not None else 'unavailable'}")
    # Eyad - 260727 - GA Part 2 | One row per run
    html_table(("Run", "Seed", "Outcome", "Generations", "Time", "Conflicts"), [
        (index, result.seed, reasons.get(result.termination_reason, result.termination_reason),
         result.generations_completed, _format_ms(result.elapsed_ms),
         "—" if result.conflicts is None else result.conflicts)
        for index, result in enumerate(results, start=1)], "runs-table")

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
    render_evolution_history(history, solution_generation=solution_generation)
    return results[best_run]


# Shared table helpers (final polish)
SOLVER_NAMES = {"BT": "Backtracking", "GA": "Genetic", "MA": "Memetic"}


def _format_ms(ms):
    """Show short times in milliseconds and long ones in seconds."""
    return f"{ms:.3g} ms" if ms < 1000 else f"{ms / 1000:.2f} s"


def html_table(headers, rows, key):
    """Show a compact table that fits its panel: no sideways scrolling."""
    head = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>" for row in rows)
    st.html(f'<table class="compact-table {key}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


# Hasnaa - 260759 - MA Part 2 | Compare collected runs for the current graph
def render_comparison(results):
    """Show one small table per goal and time limit."""
    with st.container(key="algorithm_comparison"), st.expander("Algorithm comparison"):
        st.caption("Each table uses the same graph, goal and time limit. Cancelled runs are left out.")
        for (goal, k, seconds), rows in comparison_groups(results):
            target = "Minimum colours" if goal == "minimum" else f"Target k = {k}"
            st.markdown(f"**{target}** · {seconds:g} s limit")
            counts = Counter(row["Solver"] for row in rows)
            numbers = Counter()
            table, notes = [], []
            for row in rows:
                solver = SOLVER_NAMES[row["Solver"]]
                numbers[solver] += 1
                # Same solver with different settings: number the rows and name the settings below.
                label = f"{solver} {numbers[solver]}" if counts[row["Solver"]] > 1 else solver
                if counts[row["Solver"]] > 1:
                    notes.append(f"{label}: {row['Settings']}")
                runtime = row["Mean time (ms)"]
                table.append((label, f"{row['Successful']}/{row['Runs']}",
                              _format_ms(runtime) if runtime is not None else "—",
                              row["Fewest colours in success"] or "—",
                              "—" if row["Lowest conflicts"] is None else row["Lowest conflicts"]))
            html_table(("Solver", "Solved", "Avg. time", "Colours", "Conflicts"), table, "comparison-table")
            for note in notes:
                st.caption(note)
