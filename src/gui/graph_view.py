"""Render graph inputs and solver colourings in the workspace."""

from base64 import b64encode
from math import cos, pi, sin

import streamlit as st

from ..models import Graph, SolverResult
from .theme import DEFAULT_THEME, get_palette


# Ziad Mostafa - 257403 - MA Part 1
# Graph visualisation.
def render_graph(graph: Graph, result: SolverResult | None = None) -> None:
    """Draw the graph, using a complete solver assignment when available.

    Vertex positions stay fixed when colours change. Incomplete assignments
    fall back to the original graph. Same-colour edges are drawn in red.
    """
    palette = get_palette(st.session_state.get("appearance", DEFAULT_THEME))
    colouring = result.colouring if result is not None else None
    if colouring is not None and (
        len(colouring) != graph.vertex_count or any(type(c) is not int or c < 1 for c in colouring)
    ):
        colouring = None

    n = graph.vertex_count
    positions = [(250, 250)] if n == 1 else [
        (round(250 + 218 * cos(2 * pi * i / n - pi / 2), 2),
         round(250 + 218 * sin(2 * pi * i / n - pi / 2), 2))
        for i in range(n)
    ]
    edges, conflicts = [], []
    for u, v in graph.edges:
        x1, y1 = positions[u]
        x2, y2 = positions[v]
        segments = conflicts if colouring is not None and colouring[u] == colouring[v] else edges
        segments.append(f"M{x1} {y1}L{x2} {y2}")

    # Group edges into paths so dense graphs do not add one SVG element per edge.
    opacity = 0.16 if len(graph.edges) > n * 8 else 0.65
    conflict_colour = "#B3263C" if palette["scheme"] == "light" else "#FF8080"
    drawing = [
        f'<path d="{" ".join(edges)}" stroke="{palette["muted"]}" opacity="{opacity}"/>',
        f'<path d="{" ".join(conflicts)}" stroke="{conflict_colour}" stroke-width="2"/>',
    ]
    # Leave space between neighbours on the ring as the vertex count grows.
    radius = min(22.4, 650 / n)
    outline = min(0.8, radius * 0.06)
    for i, ((x, y), label) in enumerate(zip(positions, graph.display_labels)):
        fill = palette["surface"]
        title = f"Vertex {label}"
        if colouring is not None:
            colour = colouring[i]
            fill = f"hsl({colour * 137.508 % 360:.2f}, 62%, 68%)"
            title += f", colour {colour}"
        drawing.append(
            f'<circle cx="{x}" cy="{y}" r="{radius:.2f}" fill="{fill}" stroke="{palette["text"]}" '
            f'stroke-width="{outline:.2f}"><title>{title}</title></circle>'
        )
        if n <= 32:
            text_colour = palette["text"] if colouring is None else "#17253B"
            drawing.append(
                f'<text x="{x}" y="{y}" fill="{text_colour}" text-anchor="middle" '
                f'dominant-baseline="central" font-size="{radius * 0.75:.2f}" pointer-events="none">{label}</text>'
            )

    edge_label = "conflicting edge" if len(conflicts) == 1 else "conflicting edges"
    status = "Original graph" if colouring is None else f"Colouring · {len(conflicts)} {edge_label}"
    # Streamlit sanitises inline SVG in HTML. Embed the drawing as an image.
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 500" fill="none">'
        f'{"".join(drawing)}</svg>'
    )
    image = b64encode(svg.encode("utf-8")).decode("ascii")
    st.html(
        '<div style="height:calc(100dvh - 7rem);padding:5rem 1rem 0;box-sizing:content-box;'
        'display:grid;grid-template-rows:minmax(0,1fr) auto;text-align:center">'
        f'<img src="data:image/svg+xml;base64,{image}" alt="{status}" '
        'style="display:block;width:100%;height:100%;object-fit:contain">'
        f'<small style="color:{palette["muted"]}">{status}</small></div>'
    )
