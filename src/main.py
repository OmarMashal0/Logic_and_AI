# Omar Mashal - 260680 | Streamlit application setup
"""Launch from the repository root: streamlit run src/main.py."""
import sys
from pathlib import Path

# Streamlit executes this file as a script; expose the repository package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.gui.graph_input import render_workspace_page
from src.gui.graph_view import render_graph

# Ziad Mostafa - 257403 - MA Part 1 | Connect the graph renderer
render_workspace_page(graph_renderer=render_graph)
