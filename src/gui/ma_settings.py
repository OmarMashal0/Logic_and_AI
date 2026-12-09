"""Render the shared evolutionary settings and MA repair controls."""

import streamlit as st

from .ga_settings import render_ga_settings


# Hasnaa - 260759 - MA Part 2 | MA settings and repair limit
# TODO(Ziad Mostafa - 257403): rewrite this section; then it becomes his
MA_DEFAULTS = {"repair_iterations": 1, "runs": 1}


def render_ma_settings(disabled=False):
    """Return validated MA settings and the requested number of runs."""
    def repair_and_runs():
        """Show the MA repair limit beside the repeated-run count."""
        repair, runs = st.columns(2, gap="small")
        repair.number_input("Repair iteration limit", min_value=0, step=1,
                            key="ma_repair_iterations", disabled=disabled)
        repair.caption("Maximum improving moves per child. Zero skips repair.")
        runs.number_input("Repeated runs", min_value=1, step=1, key="ma_runs", disabled=disabled)

    settings = render_ga_settings(disabled, show_title=False, prefix="ma", extra_defaults=MA_DEFAULTS,
                                  extra_fields=repair_and_runs)
    if settings is not None:
        settings["repair_iterations"] = st.session_state["ma_repair_iterations"]
    return settings, st.session_state["ma_runs"]
