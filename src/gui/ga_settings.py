# Nada - 256484 - GA Part 1

"""Render GA controls and validate the settings passed to the runner.

GA widget state uses the ga_ prefix. The returned keys describe the run
configuration independently of the widget labels and preset names.
"""

from math import isfinite

import streamlit as st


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


def _apply_preset():
    """Apply the preset's population size, maximum generations, and time limit."""
    preset = st.session_state["ga_preset"]
    if preset in PRESETS:
        for field, value in PRESETS[preset].items():
            st.session_state[f"ga_{field}"] = value


def _clear_preset():
    """Show Custom after a manual edit to a preset-controlled field."""
    st.session_state["ga_preset"] = None


def _restore_defaults():
    """Reset GA widget state, including hidden fields and the preset."""
    for field, value in DEFAULTS.items():
        st.session_state[f"ga_{field}"] = value


def _render_heading(disabled, show_title):
    """Render the parameter actions and optional standalone title."""
    with st.container(horizontal=True, horizontal_alignment="distribute" if show_title else "right",
                      vertical_alignment="center", gap="small"):
        if show_title:
            st.html('<div class="section-heading"><strong>Genetic Algorithm (GA)</strong></div>',
                    width="content")
        with st.container(horizontal=True, horizontal_alignment="right",
                          vertical_alignment="center", width="content", gap="small"):
            st.button("Restore defaults", key="ga_restore_defaults",
                      on_click=_restore_defaults, disabled=disabled)
            with st.popover("Help", key="ga_help"):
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
                    f"- **Population initialisation:** {RANDOM} uses only random chromosomes. "
                    f"{GREEDY} uses only greedy chromosomes and may reduce population diversity. "
                    f"{MIXED} balances greedy and random chromosomes using your chosen count."
                )


# Nada - 256484 - GA Part 1 | Run and population settings
def _render_search_parameters(disabled):
    """Render search controls and return their values for validation."""
    left, right = st.columns(2, gap="small")
    left.selectbox(
        "Preset", tuple(PRESETS), index=None, key="ga_preset", placeholder="Custom",
        on_change=_apply_preset, disabled=disabled,
    )
    k = right.number_input(
        "Colour target (k)", min_value=1, step=1, key="ga_k", disabled=disabled,
    )

    left, right = st.columns(2, gap="small")
    population_size = left.number_input(
        "Population size", min_value=1, step=1, key="ga_population_size",
        on_change=_clear_preset, disabled=disabled,
    )
    max_generations = right.number_input(
        "Maximum generations", min_value=1, step=1, key="ga_max_generations",
        on_change=_clear_preset, disabled=disabled,
    )

    left, right = st.columns(2, gap="small")
    mutation_rate = left.number_input(
        "Mutation rate", min_value=0.0, max_value=1.0, step=0.01, format="%.2f",
        key="ga_mutation_rate", disabled=disabled,
    )
    crossover_rate = right.number_input(
        "Crossover rate", min_value=0.0, max_value=1.0, step=0.01, format="%.2f",
        key="ga_crossover_rate", disabled=disabled,
    )

    left, right = st.columns(2, gap="small")
    time_limit_s = left.number_input(
        "Time limit (seconds)", min_value=0.01, step=0.01, format="%.2f", key="ga_time_limit_s",
        on_change=_clear_preset, disabled=disabled,
    )
    seed = right.number_input(
        "Random seed", step=1, key="ga_seed", disabled=disabled,
    )
    return {
        "k": k, "population_size": population_size, "max_generations": max_generations,
        "time_limit_s": time_limit_s, "mutation_rate": mutation_rate,
        "crossover_rate": crossover_rate, "seed": seed,
    }


def _render_population_settings(population_size, disabled):
    """Return the selection method, tournament size and effective greedy count."""
    with st.expander("Population & Selection"):
        left, right = st.columns(2, gap="small")
        method = left.selectbox(
            "Selection method", tuple(SELECTION_LABELS), format_func=SELECTION_LABELS.get,
            key="ga_selection_method", disabled=disabled,
        )
        initialisation = right.selectbox(
            "Population initialisation", (RANDOM, GREEDY, MIXED),
            key="ga_initialisation", disabled=disabled,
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
                "Tournament size", min_value=1, step=1, key="ga_tournament_size",
                disabled=disabled,
            )
        if show_greedy_count:
            greedy_count = right.number_input(
                "Greedy chromosome count", min_value=0, step=1, key="ga_greedy_count",
                disabled=disabled,
            )
            # Omit the split while an invalid count would imply a negative remainder.
            if 0 <= greedy_count <= population_size:
                right.caption(f"{greedy_count} greedy · {population_size - greedy_count} random")
    return {
        "selection_method": method, "tournament_size": tournament_size,
        "greedy_count": greedy_count,
    }


# Nada - 256484 - GA Part 1 | Settings validation and rendering
def validate_ga_settings(settings):
    """Raise ValueError for invalid values in a complete GA configuration.

    Match the GA solver's input bounds and use labels from this form.
    """
    positive_integers = {
        "k": "Colour target", "population_size": "Population size",
        "max_generations": "Maximum generations", "tournament_size": "Tournament size",
    }
    for key, label in positive_integers.items():
        value = settings[key]
        if type(value) is not int or value < 1:
            raise ValueError(f"{label} must be a positive integer.")

    seconds = settings["time_limit_s"]
    if type(seconds) not in (int, float) or not isfinite(seconds) or seconds <= 0:
        raise ValueError("Time limit must be positive, finite seconds.")
    for key, label in (("mutation_rate", "Mutation rate"), ("crossover_rate", "Crossover rate")):
        value = settings[key]
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ValueError(f"{label} must be between 0 and 1.")

    if settings["selection_method"] not in SELECTION_LABELS:
        raise ValueError("Choose Tournament, Roulette Wheel or Rank-Based selection.")
    greedy_count = settings["greedy_count"]
    if type(greedy_count) is not int or not 0 <= greedy_count <= settings["population_size"]:
        raise ValueError("Greedy chromosome count must be between zero and the population size.")
    if type(settings["seed"]) is not int:
        raise ValueError("Random seed must be an integer.")


def render_ga_settings(disabled=False, *, show_title=True):
    """Return validated GA settings, or display an error and return None.

    The worker passes this dictionary to the GA runner, using seed for the
    first run. The form translates the initialisation choice into greedy_count.
    Hide the title when the caller provides an expander heading.
    """
    for field, value in DEFAULTS.items():
        st.session_state.setdefault(f"ga_{field}", value)

    # Reassign these keys before rendering so Streamlit keeps hidden widget values.
    for key in ("ga_tournament_size", "ga_greedy_count"):
        st.session_state[key] = st.session_state[key]

    _render_heading(disabled, show_title)
    settings = _render_search_parameters(disabled)
    settings.update(_render_population_settings(settings["population_size"], disabled))
    try:
        validate_ga_settings(settings)
    except ValueError as error:
        st.error(str(error))
        return None
    return settings
