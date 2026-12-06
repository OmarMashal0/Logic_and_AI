"""Render graph input and coordinate solver jobs in the Streamlit workspace."""
from pathlib import Path
import streamlit as st
from ..graph_io import parse_manual, parse_dimacs, validate_colouring, to_dimacs
from ..models import MAX_VERTICES, SolverSettings
from ..reporting import result_json, result_csv, summarize_results
from .search_job import SearchJob
from .layout import apply_workspace_style, enable_workspace_resize
from .theme import DEFAULT_THEME, apply_theme
from .ga_settings import DEFAULTS as GA_DEFAULTS, render_ga_settings
from .ma_settings import MA_DEFAULTS, render_ma_settings
from .results_view import render_comparison, render_evolution_history, render_evolution_results

DATA = Path(__file__).resolve().parents[2] / "data"


# Omar Mashal - 260680 | Shared graph input and session state
def _clear_result():
    """Clear old results."""
    for key in ("result", "result_graph", "history", "evolution_batch",
                "evolution_run_config", "run_error"):
        st.session_state.pop(key, None)


def _invalidate_graph():
    """Clear old graph checks and results after an edit."""
    st.session_state.pop("graph_preview", None)
    st.session_state.pop("input_error", None)
    st.session_state.pop("comparison_results", None)
    _clear_result()


def _reset():
    """Reset graph input and results."""
    job = st.session_state.pop("job", None)
    if job is not None:
        job.cancel()
    _invalidate_graph()
    st.session_state["vertex_count"] = 4
    st.session_state["label_base"] = 1
    st.session_state["edge_text"] = ""
    st.session_state["input_source"] = "Manual input"
    st.session_state["upload_version"] = st.session_state.get("upload_version", 0) + 1


def parse_current_input():
    """Check whichever graph input is selected."""
    source, n, text, raw, name = st.session_state["input_candidate"]
    if source == "Manual input":
        return parse_manual(n, text, st.session_state.get("label_base", 1))
    if source == "Upload DIMACS file":
        if raw is None:
            raise ValueError("Choose a .col graph file first.")
        return parse_dimacs(raw, name)
    return parse_dimacs((DATA / name).read_bytes(), name)


# Ziad Mostafa - 257403 - MA Part 1 | Reuse the preview for graph details and Run
def _graph_preview():
    """Return the parsed graph or error until a graph input changes."""
    if "graph_preview" not in st.session_state:
        try:
            st.session_state["graph_preview"] = (parse_current_input(), None)
        except (ValueError, OSError) as exc:
            st.session_state["graph_preview"] = (None, str(exc))
    return st.session_state["graph_preview"]


# Omar Mashal - 260680 | Graph input controls and details
def render_graph_input(disabled: bool = False, settings_renderer=None):
    """Show graph input and return the preview for the current valid input."""
    st.html('<div class="section-heading"><strong>Graph</strong></div>')
    source = st.segmented_control("Input source", ("Manual input", "Upload DIMACS file", "Benchmark"),
                      format_func={"Manual input": "Manual", "Upload DIMACS file": "Upload", "Benchmark": "Dataset"}.get,
                      default="Manual input", required=True, width="stretch", label_visibility="collapsed", key="input_source", disabled=disabled,
                      on_change=_invalidate_graph)
    upload = None
    selected = None
    if source == "Manual input":
        parameters, edges_panel = st.columns([1.5, 1], gap="medium")
        with parameters:
            n = st.number_input("Vertex count", min_value=1, max_value=MAX_VERTICES,
                                value=4, step=1, key="vertex_count", disabled=disabled,
                                on_change=_invalidate_graph)
            base = st.session_state.get("label_base", 1)
            st.caption(f"Vertex numbers: {base} to {n + base - 1}.")
        with edges_panel:
            text = st.text_area("Edges", height=240, value="1 2\n2 3\n3 1\n3 4", key="edge_text",
                                disabled=disabled, on_change=_invalidate_graph)
            st.caption("One undirected edge per line, e.g. 1 2. Blank lines are allowed.")

    elif source == "Upload DIMACS file":
        version = st.session_state.get("upload_version", 0)
        upload = st.file_uploader("DIMACS graph (.col)", type=["col"], key=f"upload_{version}",
                                  disabled=disabled, on_change=_invalidate_graph)
        st.caption("UTF-8 text, up to 8 MiB. DIMACS vertex labels start at 1.")
    else:
        selected = st.selectbox("Graph", sorted(p.name for p in DATA.glob("*.col")),
                                key="benchmark", disabled=disabled, on_change=_invalidate_graph)
    if settings_renderer is not None:
        with st.container(key="search_section", gap="xxsmall"):
            settings_renderer()
    st.session_state["input_candidate"] = (
        source, int(n) if source == "Manual input" else None,
        text if source == "Manual input" else None,
        upload.getvalue() if upload is not None else None,
        upload.name if upload is not None else selected,
    )
    st.button("Reset graph", key="reset_graph", on_click=_reset, disabled=disabled)
    parsed, error = _graph_preview()
    if error and (source != "Upload DIMACS file" or upload is not None or st.session_state.get("input_error")):
        st.error(error)
    if parsed is not None:
        graph = parsed.graph
        isolated = sum(not neighbours for neighbours in graph.adjacency)
        st.success(f"Graph valid: {graph.vertex_count} vertices, {len(graph.edges)} edges.")
        with st.expander("Graph details"):
            st.write("Isolated vertices:", isolated)
            st.write("Duplicate/reversed records ignored:", parsed.duplicates_ignored)
            st.write("Vertex labels:", ", ".join(map(str, graph.display_labels)))
            with st.container(height=180, border=False):
                st.table([{"From": u + graph.label_base, "To": v + graph.label_base}
                          for u, v in graph.edges[:200]])
            if len(graph.edges) > 200:
                st.caption("Showing the first 200 edges; solving uses every edge.")
            st.download_button("Save graph", to_dimacs(graph), "graph.col", "text/plain")
    return parsed


# Omar Mashal - 260680 | Backtracking results and exports
def _render_result(graph, result):
    """Show the result and whether the minimum was proved."""
    if result.valid and not validate_colouring(graph, result.colouring, result.target_k):
        st.error("The returned colouring failed validation. Do not use this result.")
        return
    if result.minimum_proved:
        st.success(f"Minimum proved: {result.colours_used} colours. Smaller colour targets were ruled out.")
    elif result.infeasible:
        st.warning(f"This graph cannot be coloured with {result.target_k} colours. The search was exhaustive.")
    elif result.valid and result.goal == "fixed_k":
        st.success(f"Valid colouring found using {result.colours_used} colours. Minimum not proved.")
    elif result.valid:
        st.warning(f"Best colouring uses {result.colours_used} colours. Minimum not proved.")
    else:
        st.warning("Search stopped without a complete colouring. This does not prove impossibility.")
    names = {"solution_found": "Solution found", "search_exhausted": "Search exhausted",
             "time_limit": "Time limit", "call_limit": "Call limit", "cancelled": "Cancelled"}
    colour_count = result.colours_used if result.valid else "Unavailable"
    st.markdown(f"**Colours:** {colour_count} | **Runtime:** {result.elapsed_ms:.3f} ms | **Calls:** {result.recursive_calls:,}")
    summary = summarize_results(st.session_state.get("history", [result]))
    st.caption(f"{names[result.termination_reason]} | Completed goals: {summary['successes']}/{summary['runs']} ({summary['success_rate_percent']:.0f}%).")
    with st.expander("Result details"):
        if result.goal == "minimum":
            st.write("Proved lower bound:", result.lower_bound)
            st.write("Feasible upper bound:", result.upper_bound)
        st.caption(f"Assignments: {result.assignments:,} | Backtracks: {result.backtracks:,}")
        st.caption("Targets tested: " + ", ".join(map(str, result.targets_tested)))
        st.caption(f"Conflicts: {result.conflicts if result.conflicts is not None else 'unavailable'}")
        st.caption("Run history resets when input/settings change. Repeated exact runs measure timing variation.")
        if result.colouring is not None:
            with st.container(height=200, border=False):
                st.table([{"Vertex": v, "Colour": c} for v, c in zip(graph.display_labels, result.colouring)])
    a, b = st.columns(2)
    a.download_button("Export JSON", result_json(graph, result), "result.json", "application/json")
    b.download_button("Export CSV", result_csv(graph, result), "result.csv", "text/csv")


# Omar Mashal - 260680 | Streamlit graph panel and appearance controls
def render_graph_panel(parsed=None, result=None, graph_renderer=None):
    """Show the graph area, title and appearance control."""
    with st.container(border=False, key="graph_canvas"):
        st.html('<div class="graph-grid" aria-hidden="true"></div>')
        with st.container(horizontal=True, horizontal_alignment="distribute",
                          vertical_alignment="top", wrap=False, key="graph_header"):
            with st.container(gap="xxsmall", key="graph_heading"):
                st.subheader("Graph view", anchor=False, width="content")
                if parsed is None:
                    st.caption("Enter a valid graph to preview it.")
                elif graph_renderer is None:
                    st.caption(f"{parsed.graph.vertex_count} vertices | {len(parsed.graph.edges)} edges")
                    st.caption("The graph will appear here.")
            st.segmented_control("Appearance", ("Light", "Navy", "Dark"),
                                 default=DEFAULT_THEME, required=True, key="appearance",
                                 label_visibility="collapsed", width="content")
        with st.container(border=False, key="graph_drawing"):
            if parsed is not None and graph_renderer is not None:
                graph_renderer(parsed.graph, result)


# Eyad - 260727 - GA Part 2 | GA progress, results and cancellation
@st.fragment(run_every=0.2)
def _poll_job():
    """Poll the worker, render live updates and signal cancellation on Stop.

    Publish completed results to session state and rerun the page to unlock
    the inputs. GA charts use a snapshot of the active run's scored history.
    """
    job = st.session_state.get("job")
    if job is None:
        return
    if job.done.is_set():
        _, result, error = job.snapshot()
        st.session_state.pop("job", None)
        if error is not None:
            st.session_state["run_error"] = error
        # Hasnaa - 260759 - MA Part 2 | Publish shared evolutionary results and comparison trials
        elif job.algorithm in ("ga", "ma"):
            st.session_state["evolution_batch"] = result
            st.session_state["evolution_run_config"] = (job.algorithm, job.settings, job.runs)
            st.session_state.setdefault("comparison_results", []).extend(result[0])
        else:
            st.session_state["result"] = result
            st.session_state["result_graph"] = job.graph
            st.session_state.setdefault("history", []).append(result)
            st.session_state.setdefault("comparison_results", []).append(result)
        st.rerun()
    progress, _, _ = job.snapshot()
    history = []
    if job.algorithm in ("ga", "ma"):
        run, generation, best, history = progress or (0, None, None, [])
        status = "Stopping…" if job.stopping else f"Running {job.algorithm.upper()}"
        st.info(f"{status} · {job.elapsed_s:.2f} s elapsed")
        if run:
            current = "Initialising population" if generation is None else f"Generation {generation}"
            conflicts = "Pending" if best is None else str(best)
            st.caption(f"Run {run}/{job.runs} · {current} · Best conflicts: {conflicts}")
        generations = max(0, len(history) - 1)
        run_fraction = generations / job.settings["max_generations"]
        fraction = (max(0, run - 1) + run_fraction) / job.runs
        st.progress(fraction, text="Progress through the configured generation budget")
    else:
        st.info("Searching. You can stop the run at any time.")
        if progress:
            st.write(f"Testing {progress.target_k} colours; {progress.recursive_calls:,} recursive calls; {progress.elapsed_ms / 1000:.2f} seconds.")
    if st.button("Stop", key="stop_solver", disabled=job.stopping):
        job.cancel()
    if job.stopping and job.algorithm == "backtracking":
        st.info("Stopping...")
    if history:
        render_evolution_history(history)


# Omar Mashal - 260680 | Backtracking goal and search limits
def _render_backtracking_goal(running):
    """Show the Backtracking goal and its conditional colour target."""
    st.session_state["goal"] = st.session_state.get("goal", "Find minimum colours")
    goal_label = st.segmented_control(
        "Goal", ("Find minimum colours", "Find a colouring with k colours"),
        format_func={"Find minimum colours": "Minimum colours",
                     "Find a colouring with k colours": "Fixed colour target"}.get,
        required=True, width="stretch", key="goal", disabled=running, on_change=_clear_result)
    goal = "minimum" if goal_label == "Find minimum colours" else "fixed_k"
    st.session_state["target_k"] = st.session_state.get("target_k", 3)
    k = None
    if goal == "fixed_k":
        k = st.number_input("Colour target (k)", min_value=1, max_value=MAX_VERTICES,
                            step=1, key="target_k", disabled=running,
                            on_change=_clear_result)
    return goal, int(k) if k is not None else None


def _render_backtracking_limits(disabled):
    """Show the optional Backtracking search limits."""
    st.session_state["seconds"] = st.session_state.get("seconds", 30.0)
    st.session_state["calls"] = st.session_state.get("calls", 0)
    limits = st.columns(2, gap="small")
    seconds = limits[0].number_input(
        "Time limit (seconds)", min_value=0.01, max_value=300.0,
        step=1.0, key="seconds", disabled=disabled, on_change=_clear_result)
    calls = limits[1].number_input(
        "Recursive call limit", min_value=0, step=1000, key="calls",
        disabled=disabled, on_change=_clear_result)
    st.caption("0 calls means no call limit. The time limit covers the whole search.")
    return seconds, int(calls) or None


# Eyad - 260727 - GA Part 2 | Algorithm selection and GA controls.
def _render_algorithm_settings(running):
    """Return the chosen algorithm, validated settings and requested run count.

    Settings are None for an invalid evolutionary configuration. Keep hidden
    widget values in session state so switching algorithms preserves edits.
    """
    st.html('<div class="section-heading"><strong>Search</strong></div>')
    labels = {"backtracking": "BT", "ga": "GA", "ma": "MA"}
    algorithm = st.segmented_control(
        "Algorithm", tuple(labels), format_func=labels.get, default="backtracking",
        required=True, width="stretch", key="algorithm", disabled=running,
        on_change=_clear_result,
    )
    if algorithm == "backtracking":
        goal, k = _render_backtracking_goal(running)
    else:
        # Keep the BT goal while its widgets are hidden.
        for key in ("goal", "target_k"):
            if key in st.session_state:
                st.session_state[key] = st.session_state[key]
        st.markdown("**Goal**  \nFixed colour target")

    # Hasnaa - 260759 - MA Part 2 | Keep evolutionary settings independent
    for prefix in ("ga", "ma"):
        if algorithm != prefix:
            for field in (*GA_DEFAULTS, *MA_DEFAULTS):
                key = f"{prefix}_{field}"
                if key in st.session_state:
                    st.session_state[key] = st.session_state[key]

    with st.expander("Advanced settings", expanded=True,
                     key=f"advanced_settings_{algorithm}"):
        if st.session_state.get("input_source", "Manual input") == "Manual input":
            st.segmented_control("Vertex numbering", (1, 0), default=1,
                                 required=True, key="label_base", disabled=running,
                                 on_change=_invalidate_graph)
        elif "label_base" in st.session_state:
            st.session_state["label_base"] = st.session_state["label_base"]
        with st.expander("Backtracking (BT)", expanded=algorithm == "backtracking"):
            seconds, calls = _render_backtracking_limits(running or algorithm != "backtracking")
        with st.expander("Genetic Algorithm (GA)", expanded=algorithm == "ga"):
            if algorithm == "ga":
                ga_settings = render_ga_settings(disabled=running, show_title=False,
                                                 extra_defaults={"runs": 1})
                runs = st.number_input("Repeated runs", min_value=1, step=1,
                                       key="ga_runs", disabled=running)
        # Hasnaa - 260759 - MA Part 2 | MA settings and repeated runs
        ma_settings, ma_runs = render_ma_settings(selected=algorithm == "ma", disabled=running)
    if algorithm == "ma":
        return algorithm, ma_settings, ma_runs
    if algorithm == "ga":
        return algorithm, ga_settings, runs
    return algorithm, SolverSettings(goal, k, seconds, calls), 1


# Omar Mashal - 260680 | Streamlit workspace setup and panel layout
def render_workspace_page(graph_renderer=None):
    """Show controls on the left and the graph on the right."""
    st.set_page_config(page_title="Graph Colouring Solver", layout="wide")
    apply_workspace_style()
    apply_theme(st.session_state.get("appearance", DEFAULT_THEME))
    running = "job" in st.session_state
    with st.container(key="split_workspace"):
        controls, workspace = st.columns([45, 55], gap="small")
        with controls, st.container(border=False, key="controls_panel", gap="xxsmall"):
            with st.container(key="project_heading", gap="xxsmall"):
                st.html('<div class="workbench-title"><strong>Graph Colouring</strong><span>Solver</span></div>')
            algorithm, runs = "backtracking", 1
            settings = None

            def search_controls():
                """Read settings across the full controls panel."""
                nonlocal algorithm, settings, runs
                algorithm, settings, runs = _render_algorithm_settings(running)
            with st.container(gap="xxsmall", key="graph_input_section"):
                parsed = render_graph_input(running, settings_renderer=search_controls)
            if "job" in st.session_state:
                _poll_job()
            if st.session_state.get("run_error"):
                st.error(st.session_state["run_error"])
            graph_result = st.session_state.get("result")
            if graph_result is not None:
                st.html('<div class="section-heading"><strong>Result</strong></div>')
                _render_result(st.session_state["result_graph"], graph_result)
            # Hasnaa - 260759 - MA Part 2 | Share evolutionary results; retain comparison trials
            if ("evolution_batch" in st.session_state
                    and st.session_state["evolution_run_config"] != (algorithm, settings, runs)):
                st.session_state.pop("evolution_batch")
                st.session_state.pop("evolution_run_config")
            if "evolution_batch" in st.session_state:
                st.html('<div class="section-heading"><strong>Result</strong></div>')
                graph_result = render_evolution_results(st.session_state["evolution_batch"], runs)
            if st.session_state.get("comparison_results"):
                render_comparison(st.session_state["comparison_results"])
            # Eyad - 260727 - GA Part 2 | Run and worker startup
            with st.container(key="run_action"):
                if st.button("Run solver", key="run_solver", type="primary", width="stretch",
                             disabled=running or settings is None):
                    st.session_state.pop("result", None)
                    st.session_state.pop("evolution_batch", None)
                    st.session_state.pop("evolution_run_config", None)
                    st.session_state.pop("run_error", None)
                    parsed, error = _graph_preview()
                    if parsed is None:
                        st.session_state["input_error"] = error
                        st.rerun()
                    st.session_state.pop("input_error", None)
                    job = SearchJob(parsed.graph, settings, algorithm=algorithm, runs=runs)
                    st.session_state["job"] = job
                    job.start()
                    st.rerun()
        with workspace:
            # Ziad Mostafa - 257403 - MA Part 1 | Supply the graph and current colouring
            render_graph_panel(parsed, graph_result, graph_renderer)
    enable_workspace_resize()
