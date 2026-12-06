# Omar Mashal - 260680 | Streamlit workspace layout
"""Load the split-panel styles and resize script."""
from pathlib import Path
import streamlit as st

ASSETS = Path(__file__).with_name("assets")


def apply_workspace_style():
    """Load workspace styles."""
    st.html((ASSETS / "workspace.css").read_text(encoding="utf-8"))


def enable_workspace_resize():
    """Enable dragging after both panels are shown."""
    st.html((ASSETS / "workspace.js").read_text(encoding="utf-8"), unsafe_allow_javascript=True)
