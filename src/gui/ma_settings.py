"""Render the shared evolutionary settings and MA repair controls."""

import streamlit as st

from .ga_settings import render_ga_settings


# Hasnaa - 260759 - MA Part 2 | MA settings and repair limit
MA_DEFAULTS = {"repair_iterations": 1, "runs": 1}


def render_ma_settings(selected=False, disabled=False):
    """Return validated MA settings and the requested number of runs."""
    with st.expander("Memetic Algorithm (MA)", expanded=selected):
        if not selected:
            return None, 1
        settings = render_ga_settings(disabled, show_title=False, prefix="ma", extra_defaults=MA_DEFAULTS)
        repair, runs = st.columns(2, gap="small")
        limit = repair.number_input("Repair iteration limit", min_value=0, step=1,
                                    key="ma_repair_iterations", disabled=disabled,
                                    help="Maximum improving moves per child. Zero skips repair.")
        count = runs.number_input("Repeated runs", min_value=1, step=1,
                                  key="ma_runs", disabled=disabled)
        if settings is not None:
            settings["repair_iterations"] = limit
        return settings, count
