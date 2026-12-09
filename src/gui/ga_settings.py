# Nada - 256484 - GA Part 1

"""Render GA controls and validate the settings passed to the runner.

GA and MA use separate widget-state prefixes. The returned keys describe the run
configuration independently of the widget labels and preset names.
"""

import streamlit as st

from ..genetic import validate_ga_settings


# Nada - 256484 - GA Part 1 | Defaults and presets
PRESETS = {
    "Quick Run": {"population_size": 30, "max_generations": 100, "time_limit_s": 10.0},
    "Balanced": {"population_size": 100, "max_generations": 500, "time_limit_s": 30.0},
    "Extended Search": {"population_size": 200, "max_generations": 1000, "time_limit_s": 60.0},
}
DEFAULT_PRESET = "Balanced"
RANDOM, GREEDY, MIXED = "Random", "Greedy", "Mixed"
DEFAULTS = {
    "preset": DEFAULT_PRESET,
    "k": 4,
    **PRESETS[DEFAULT_PRESET],
    "mutation_rate": 0.05,
    "crossover_rate": 0.80,
    "selection_method": "tournament",
    "tournament_size": 2,
    "initialisation": RANDOM,
    "greedy_count": 1,
    "seed": 42,
}
# Use the backend's selection names as values and readable labels in the GUI.
SELECTION_LABELS = {
    "tournament": "Tournament",
    "roulette": "Roulette Wheel",
    "rank": "Rank-Based",
}


# Ziad Mostafa - 257403 - MA Part 1 | Share the settings form with MA
def _apply_preset(prefix):
    """Apply the preset's population size, maximum generations, and time limit."""
    preset = st.session_state[f"{prefix}_preset"]
    if preset in PRESETS:
        for field, value in PRESETS[preset].items():
            st.session_state[f"{prefix}_{field}"] = value


def _clear_preset(prefix):
    """Show Custom after a manual edit to a preset-controlled field."""
    st.session_state[f"{prefix}_preset"] = None


def _restore_defaults(prefix, defaults):
    """Reset the selected form, including hidden fields and the preset."""
    for field, value in defaults.items():
        st.session_state[f"{prefix}_{field}"] = value


def _render_heading(disabled, show_title, prefix, defaults):
    """Render the parameter actions and optional standalone title."""
    with st.container(horizontal=True, horizontal_alignment="distribute" if show_title else "right",
                      vertical_alignment="center", gap="small"):
        if show_title:
            st.html('<div class="section-heading"><strong>Genetic Algorithm (GA)</strong></div>',
                    width="content")
        with st.container(horizontal=True, horizontal_alignment="right",
                          vertical_alignment="center", width="content", gap="small"):
            st.button("Restore defaults", key=f"{prefix}_restore_defaults",
                      on_click=_restore_defaults, args=(prefix, defaults), disabled=disabled)
            with st.popover("Help", key=f"{prefix}_help"):
                st.markdown(
                    "- **Preset:** Sets population size, maximum generations, and time limit.\n"
                    "- **Colour target (k):** Maximum number of colours available to each chromosome.\n"
                    "- **Population size:** Number of chromosomes in the population.\n"
                    "- **Maximum generations:** Generation limit for one run.\n"
                    "- **Mutation and crossover rates:** Probabilities from 0 to 1 used by the solver.\n"
                    "- **Time limit (seconds):** Time budget for the whole run.\n"
                    "- **Random seed:** Reuse the seed and settings to reproduce random choices.\n"
                    "- **Selection method:** How the solver chooses parents using fitness scores.\n"
                    "- **Tournament size:** Number of draws. The same chromosome can be drawn more than once.\n"
                    "- **Elitism:** The best chromosome is always copied into the next generation.\n"
                    f"- **Population initialisation:** {RANDOM} uses only random chromosomes. "
                    f"{GREEDY} uses only greedy chromosomes and may reduce population diversity. "
                    f"{MIXED} balances greedy and random chromosomes using your chosen count."
                )


# Nada - 256484 - GA Part 1 | Run and population settings
def _render_search_parameters(disabled, prefix):
    """Render search controls and return their values for validation."""
    left, right = st.columns(2, gap="small")
    left.selectbox(
        "Preset", tuple(PRESETS), index=None, key=f"{prefix}_preset", placeholder="Custom",
        on_change=_apply_preset, args=(prefix,), disabled=disabled,
    )
    k = right.number_input(
        "Colour target (k)", min_value=1, step=1, key=f"{prefix}_k", disabled=disabled,
    )

    left, right = st.columns(2, gap="small")
    population_size = left.number_input(
        "Population size", min_value=1, step=1, key=f"{prefix}_population_size",
        on_change=_clear_preset, args=(prefix,), disabled=disabled,
    )
    max_generations = right.number_input(
        "Maximum generations", min_value=1, step=1, key=f"{prefix}_max_generations",
        on_change=_clear_preset, args=(prefix,), disabled=disabled,
    )

    left, right = st.columns(2, gap="small")
    mutation_rate = left.number_input(
        "Mutation rate", min_value=0.0, max_value=1.0, step=0.01, format="%.2f",
        key=f"{prefix}_mutation_rate", disabled=disabled,
    )
    crossover_rate = right.number_input(
        "Crossover rate", min_value=0.0, max_value=1.0, step=0.01, format="%.2f",
        key=f"{prefix}_crossover_rate", disabled=disabled,
    )

    left, right = st.columns(2, gap="small")
    time_limit_s = left.number_input(
        "Time limit (seconds)", min_value=0.01, step=0.01, format="%.2f", key=f"{prefix}_time_limit_s",
        on_change=_clear_preset, args=(prefix,), disabled=disabled,
    )
    seed = right.number_input(
        "Random seed", step=1, key=f"{prefix}_seed", disabled=disabled,
    )
    return {
        "k": k, "population_size": population_size, "max_generations": max_generations,
        "time_limit_s": time_limit_s, "mutation_rate": mutation_rate,
        "crossover_rate": crossover_rate, "seed": seed,
    }


def _render_population_settings(population_size, disabled, prefix):
    """Return the selection method, tournament size and effective greedy count."""
    with st.expander("Advanced: selection & initialisation"):
        left, right = st.columns(2, gap="small")
        method = left.selectbox(
            "Selection method", tuple(SELECTION_LABELS), format_func=SELECTION_LABELS.get,
            key=f"{prefix}_selection_method", disabled=disabled,
        )
        initialisation = right.selectbox(
            "Population initialisation", (RANDOM, GREEDY, MIXED),
            key=f"{prefix}_initialisation", disabled=disabled,
        )
        # The backend receives only greedy_count: Greedy fills the population and Random uses none.
        tournament_size = DEFAULTS["tournament_size"]
        greedy_count = population_size if initialisation == GREEDY else 0
        show_tournament_size = method == "tournament"
        show_greedy_count = initialisation == MIXED
        if show_tournament_size or show_greedy_count:
            left, right = st.columns(2, gap="small")
        if show_tournament_size:
            tournament_size = left.number_input(
                "Tournament size", min_value=1, step=1, key=f"{prefix}_tournament_size",
                disabled=disabled,
            )
        if show_greedy_count:
            greedy_count = right.number_input(
                "Greedy chromosome count", min_value=0, step=1, key=f"{prefix}_greedy_count",
                disabled=disabled,
            )
            # Omit the split while an invalid count would imply a negative remainder.
            if 0 <= greedy_count <= population_size:
                right.caption(f"{greedy_count} greedy · {population_size - greedy_count} random")
    return {
        "selection_method": method, "tournament_size": tournament_size,
        "greedy_count": greedy_count,
    }


# Nada - 256484 - GA Part 1 | Settings rendering
def render_ga_settings(disabled=False, *, show_title=True, prefix="ga", extra_defaults=None,
                       extra_fields=None):
    """Return validated GA settings, or display an error and return None.

    The worker passes this dictionary to the GA runner, using seed for the
    first run. The form translates the initialisation choice into greedy_count.
    Hide the title when the caller provides its own heading. extra_fields, if
    given, draws the caller's own fields above the advanced section.
    """
    defaults = {**DEFAULTS, **(extra_defaults or {})}
    # Send saved values to widgets even when the browser remounts the GA panel.
    for field, default in defaults.items():
        key = f"{prefix}_{field}"
        st.session_state[key] = st.session_state.get(key, default)

    _render_heading(disabled, show_title, prefix, defaults)
    settings = _render_search_parameters(disabled, prefix)
    if extra_fields is not None:
        extra_fields()
    settings.update(_render_population_settings(settings["population_size"], disabled, prefix))
    try:
        validate_ga_settings(settings)
    except ValueError as error:
        st.error(str(error))
        return None
    return settings
