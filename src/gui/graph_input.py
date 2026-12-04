"""Member 1's input controls and exact-solver screen, ready for app integration."""
from pathlib import Path
import streamlit as st
from ..graph_io import parse_manual, parse_dimacs, validate_colouring, to_dimacs
from ..models import MAX_VERTICES, SolverSettings
from ..reporting import result_json, result_csv, summarize_results
from .search_job import SearchJob
from .layout import apply_workspace_style, enable_workspace_resize
from .theme import DEFAULT_THEME, apply_theme

DATA = Path(__file__).resolve().parents[2] / "data"


def _clear_result():
    """Invalidate metrics when the graph or settings change."""
    for key in ("result", "result_graph", "history"):
        st.session_state.pop(key, None)


def _invalidate_graph():
    """Require validation again after input edits; never show stale solutions."""
    st.session_state.pop("parsed_graph", None)
    st.session_state.pop("input_error", None)
    _clear_result()


def _reset():
    """Clear graph, results, file selection and run history."""
    job = st.session_state.pop("job", None)
    if job is not None:
        job.cancel()
    _invalidate_graph()
    st.session_state["vertex_count"] = 4
    st.session_state["label_base"] = 1
    st.session_state["edge_text"] = ""
    st.session_state["input_source"] = "Manual input"
    st.session_state["upload_version"] = st.session_state.get("upload_version", 0) + 1


def render_graph_input(disabled: bool = False, settings_renderer=None):
    """Render reusable controls and return the last validated ParsedGraph or None."""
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
            if settings_renderer is not None:
                settings_renderer()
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
    if source != "Manual input" and settings_renderer is not None:
        settings_renderer()
    st.session_state["input_candidate"] = (
        source, int(n) if source == "Manual input" else None,
        text if source == "Manual input" else None,
        upload.getvalue() if upload is not None else None,
        upload.name if upload is not None else selected,
    )
    st.button("Reset graph", key="reset_graph", on_click=_reset, disabled=disabled)
    if st.session_state.get("input_error"):
        st.error(st.session_state["input_error"])
    parsed = st.session_state.get("parsed_graph")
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


def _render_result(graph, result):
    """Display proof status without presenting a retained upper bound as a minimum."""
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
        st.caption(f"Assignments: {result.assignments:,} ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â· Backtracks: {result.backtracks:,}")
        st.caption("Targets tested: " + ", ".join(map(str, result.targets_tested)))
        st.caption(f"Conflicts: {result.conflicts if result.conflicts is not None else 'unavailable'}")
        st.caption("Run history resets when input/settings change. Repeated exact runs measure timing variation.")
        if result.colouring is not None:
            with st.container(height=200, border=False):
                st.table([{"Vertex": v, "Colour": c} for v, c in zip(graph.display_labels, result.colouring)])
    a, b = st.columns(2)
    a.download_button("Export JSON", result_json(graph, result), "result.json", "application/json")
    b.download_button("Export CSV", result_csv(graph, result), "result.csv", "text/csv")


def render_graph_panel(parsed=None, result=None, graph_renderer=None):
    """Full-panel graph layer with its heading and empty-state text grouped above."""
    with st.container(border=False, key="graph_canvas"):
        st.html('<div class="graph-grid" aria-hidden="true"></div>')
        with st.container(horizontal=True, horizontal_alignment="distribute",
                          vertical_alignment="top", wrap=False, key="graph_header"):
            with st.container(gap="xxsmall", key="graph_heading"):
                st.subheader("Graph view", anchor=False, width="content")
                if parsed is None:
                    st.caption("The graph will appear here. Enter and validate a graph to begin.")
                elif graph_renderer is None:
                    st.caption(f"{parsed.graph.vertex_count} vertices | {len(parsed.graph.edges)} edges")
                    st.caption("The graph will appear here.")
            st.segmented_control("Appearance", ("Light", "Navy", "Dark"),
                                 default=DEFAULT_THEME, required=True, key="appearance",
                                 label_visibility="collapsed", width="content")
        with st.container(border=False, key="graph_drawing"):
            if parsed is not None and graph_renderer is not None:
                graph_renderer(parsed.graph, result)


@st.fragment(run_every=0.2)
def _poll_job():
    """Poll the worker on the script thread; Stop never waits for search completion."""
    job = st.session_state.get("job")
    if job is None:
        return
    if job.done.is_set():
        # Completion is published after the result under the worker lock.
        # Read the final snapshot only after observing completion.
        progress, result, error = job.snapshot()
        st.session_state.pop("job", None)
        if error is not None:
            st.session_state["run_error"] = error
        else:
            st.session_state["result"] = result
            st.session_state["result_graph"] = job.graph
            st.session_state.setdefault("history", []).append(result)
        st.rerun()
    progress, _, _ = job.snapshot()
    st.info("Searching. You can stop the run at any time.")
    if progress:
        st.write(f"Testing {progress.target_k} colours; {progress.recursive_calls:,} recursive calls; {progress.elapsed_ms / 1000:.2f} seconds.")
    if st.button("Stop", key="stop_solver"):
        job.cancel()
        st.info("Stopping...")


def render_search_settings(running=False):
    """Compact search controls that can occupy the spare space beside the editor."""
    st.html('<div class="section-heading"><strong>Search</strong></div>')
    goal_label = st.segmented_control(
        "Goal", ("Find minimum colours", "Find a colouring with k colours"),
        format_func={"Find minimum colours": "Minimum colours",
                     "Find a colouring with k colours": "Fixed colour target"}.get,
        default="Find minimum colours", required=True, width="stretch", key="goal", disabled=running, on_change=_clear_result)
    goal = "minimum" if goal_label == "Find minimum colours" else "fixed_k"
    k = None
    if goal == "fixed_k":
        k = st.number_input("Colour target (k)", min_value=1, max_value=MAX_VERTICES,
                            value=3, step=1, key="target_k", disabled=running,
                            on_change=_clear_result)
    with st.expander("Advanced settings"):
        if st.session_state.get("input_source", "Manual input") == "Manual input":
            st.segmented_control("Vertex numbering", (1, 0), default=1,
                                 required=True, key="label_base", disabled=running,
                                 on_change=_invalidate_graph)
        limits = st.columns(2, gap="small")
        seconds = limits[0].number_input(
            "Time limit (seconds)", min_value=0.01, max_value=300.0,
            value=30.0, step=1.0, key="seconds", disabled=running, on_change=_clear_result)
        calls = limits[1].number_input(
            "Recursive call limit", min_value=0, value=0, step=1000, key="calls",
            disabled=running, on_change=_clear_result)
        st.caption("0 calls means no call limit. The time limit covers the whole search.")
    return SolverSettings(goal, int(k) if k is not None else None, seconds, int(calls) or None)


def render_backtracking_page(graph_renderer=None):
    """Compact 45/55 workbench; all controls left, graph alone on the right."""
    st.set_page_config(page_title="Graph Colouring Solver", layout="wide")
    apply_workspace_style()
    apply_theme(st.session_state.get("appearance", DEFAULT_THEME))
    running = "job" in st.session_state
    with st.container(key="split_workspace"):
        controls, workspace = st.columns([45, 55], gap="small")
        with controls, st.container(border=False, key="controls_panel", gap="xxsmall"):
            with st.container(key="project_heading", gap="xxsmall"):
                st.html('<div class="workbench-title"><strong>Graph Colouring</strong><span>Backtracking solver</span></div>')
            settings_value = []
            def search_controls():
                """Capture the settings rendered alongside the graph editor."""
                settings_value.append(render_search_settings(running))
            with st.container(gap="xxsmall", key="graph_input_section"):
                parsed = render_graph_input(running, settings_renderer=search_controls)
            settings = settings_value[0]
            if "job" in st.session_state:
                _poll_job()
            if st.session_state.get("run_error"):
                st.error(st.session_state["run_error"])
            if "result" in st.session_state:
                st.html('<div class="section-heading"><strong>Result</strong></div>')
                _render_result(st.session_state["result_graph"], st.session_state["result"])
            with st.container(key="run_action"):
                if st.button("Run solver", key="run_solver", type="primary", width="stretch",
                             disabled=running):
                    st.session_state.pop("result", None)
                    st.session_state.pop("run_error", None)
                    try:
                        source, n, text, raw, name = st.session_state["input_candidate"]
                        if source == "Manual input":
                            parsed = parse_manual(n, text, st.session_state.get("label_base", 1))
                        elif source == "Upload DIMACS file":
                            if raw is None:
                                raise ValueError("Choose a .col graph file first.")
                            parsed = parse_dimacs(raw, name)
                        else:
                            parsed = parse_dimacs((DATA / name).read_bytes(), name)
                        st.session_state["parsed_graph"] = parsed
                        st.session_state.pop("input_error", None)
                    except (ValueError, OSError) as exc:
                        st.session_state["input_error"] = str(exc)
                        st.rerun()
                    job = SearchJob(parsed.graph, settings)
                    st.session_state["job"] = job
                    job.start()
                    st.rerun()
        with workspace:
            render_graph_panel(parsed, st.session_state.get("result"), graph_renderer)
    enable_workspace_resize()
