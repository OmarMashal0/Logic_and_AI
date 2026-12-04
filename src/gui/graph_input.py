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


def render_graph_input(disabled: bool = False):
    """Render reusable controls and return the last validated ParsedGraph or None."""
    st.subheader("Enter your graph")
    source = st.radio("Input source", ("Manual input", "Upload DIMACS file", "Benchmark"),
                      format_func={"Manual input": "Manual", "Upload DIMACS file": "Upload", "Benchmark": "Dataset"}.get,
                      horizontal=True, key="input_source", disabled=disabled,
                      on_change=_invalidate_graph)
    upload = None
    selected = None
    if source == "Manual input":
        a, b = st.columns(2)
        n = a.number_input("Vertex count", min_value=1, max_value=MAX_VERTICES,
                           value=4, step=1, key="vertex_count", disabled=disabled,
                           on_change=_invalidate_graph)
        base = b.radio("Labels start at", (1, 0), horizontal=True, key="label_base", disabled=disabled,
                           on_change=_invalidate_graph)
        st.caption(f"Valid vertex labels: {base} to {n + base - 1}.")
        text = st.text_area("Edges", height=90, value="1 2\n2 3\n3 1\n3 4", key="edge_text",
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
    if st.button("Validate graph", key="validate_graph", disabled=disabled):
        _invalidate_graph()
        try:
            if source == "Manual input":
                parsed = parse_manual(int(n), text, base)
            elif source == "Upload DIMACS file":
                if upload is None:
                    raise ValueError("Choose a .col graph file first.")
                parsed = parse_dimacs(upload.getvalue(), upload.name)
            else:
                parsed = parse_dimacs((DATA / selected).read_bytes(), selected)
            st.session_state["parsed_graph"] = parsed
        except (ValueError, OSError) as exc:
            st.session_state["input_error"] = str(exc)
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
        st.write({"assignments": result.assignments, "backtracks": result.backtracks,
                  "colour_targets_tested": result.targets_tested, "conflicts": result.conflicts})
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


def render_backtracking_page(graph_renderer=None):
    """Compact 45/55 workbench; all controls left, graph alone on the right."""
    st.set_page_config(page_title="Graph Colouring Solver", layout="wide")
    apply_workspace_style()
    apply_theme(st.session_state.get("appearance", DEFAULT_THEME))
    running = "job" in st.session_state
    with st.container(key="split_workspace"):
        controls, workspace = st.columns([45, 55], gap="small")
        with controls, st.container(border=False, key="controls_panel", gap="xxsmall"):
            st.subheader("Graph Colouring Solver", anchor=False)
            inputs, settings_panel = st.columns([1, 1], gap="medium")
            with inputs, st.container(gap="xxsmall"):
                parsed = render_graph_input(running)
            with settings_panel, st.container(gap="xxsmall"):
                st.subheader("Search settings")
                goal_label = st.radio("Goal", ("Find minimum colours", "Find a colouring with k colours"),
                                          key="goal", disabled=running, on_change=_clear_result)
                goal = "minimum" if goal_label == "Find minimum colours" else "fixed_k"
                k = None
                if goal == "fixed_k":
                    k = st.number_input("Colour target (k)", min_value=1, max_value=MAX_VERTICES,
                                        value=3, step=1, key="target_k", disabled=running, on_change=_clear_result)
                seconds = st.number_input("Time limit (seconds)", min_value=0.01, max_value=300.0,
                                          value=30.0, step=1.0, key="seconds", disabled=running, on_change=_clear_result)
                st.markdown("**Advanced settings**")
                calls = st.number_input("Recursive call limit (0 = no call limit)", min_value=0,
                                        value=0, step=1000, key="calls", disabled=running, on_change=_clear_result)
                st.caption("Time limits apply to the whole run. A stopped search may leave the minimum unproved.")
            st.button("Reset graph", key="reset_graph", on_click=_reset, disabled=running)
            if "job" in st.session_state:
                _poll_job()
            if st.session_state.get("run_error"):
                st.error(st.session_state["run_error"])
            if "result" in st.session_state:
                _render_result(st.session_state["result_graph"], st.session_state["result"])
            with st.container(key="run_action"):
                if st.button("Run solver", key="run_solver", type="primary", width="stretch",
                             disabled=running or parsed is None):
                    st.session_state.pop("result", None)
                    st.session_state.pop("run_error", None)
                    settings = SolverSettings(goal, int(k) if k is not None else None, seconds, int(calls) or None)
                    job = SearchJob(parsed.graph, settings)
                    st.session_state["job"] = job
                    job.start()
                    st.rerun()
        with workspace:
            render_graph_panel(parsed, st.session_state.get("result"), graph_renderer)
    enable_workspace_resize()
