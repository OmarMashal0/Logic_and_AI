"""Viewport-sized two-panel layout with a client-side, keyboard-accessible divider."""
from pathlib import Path
import streamlit as st

ASSETS = Path(__file__).with_name("assets")


def apply_workspace_style():
    """Size only this workspace; small screens retain scrolling as a fallback."""
    st.html((ASSETS / "workspace.css").read_text(encoding="utf-8"))


def enable_workspace_resize():
    """Attach the trusted local divider script after both keyed panels exist."""
    st.html((ASSETS / "workspace.js").read_text(encoding="utf-8"), unsafe_allow_javascript=True)
