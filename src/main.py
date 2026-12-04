"""Launch from the repository root: streamlit run src/main.py."""
import sys
from pathlib import Path

# Streamlit executes this file as a script; expose the repository package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.gui.graph_input import render_backtracking_page

render_backtracking_page()
