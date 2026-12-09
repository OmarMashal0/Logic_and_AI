# Omar Mashal - 260680 | Streamlit theme and palette setup
"""Light, navy and dark interface colours."""
import streamlit as st

DEFAULT_THEME = "Navy"
# Each theme has its own accent: green (Light), sand (Dark), steel blue (Navy).
# Only Run is filled with it; selected options get a quiet tint.
# Text passes WCAG AA (4.5:1) and borders reach 3:1 on their surfaces.
PALETTES = {
    "Navy": {"background": "#14213A", "surface": "#1C2B47", "text": "#E6EDF7",
             "muted": "#A9B8CE", "border": "#5F7699", "accent": "#8FB1DC",
             "on_accent": "#0F1C33", "success": "#7FD6A0", "warning": "#E8BC6A",
             "error": "#FF8A8A", "scheme": "dark"},
    "Light": {"background": "#F7F6F2", "surface": "#ECE8DF", "text": "#22302A",
              "muted": "#5B6862", "border": "#8A8475", "accent": "#3D6B54",
              "on_accent": "#F7F6F2", "success": "#3E7B55", "warning": "#9A6212",
              "error": "#B3263C", "scheme": "light"},
    "Dark": {"background": "#15171B", "surface": "#22252B", "text": "#E9EBEE",
             "muted": "#A7AEB9", "border": "#6B7380", "accent": "#D9B47A",
             "on_accent": "#241A0B", "success": "#6FCF97", "warning": "#F0A060",
             "error": "#FF8080", "scheme": "dark"},
}


def get_palette(mode: str = DEFAULT_THEME) -> dict[str, str]:
    """Return a copy of the selected palette."""
    if mode not in PALETTES:
        raise ValueError("Unknown appearance mode.")
    return dict(PALETTES[mode])


def apply_theme(mode: str = DEFAULT_THEME):
    """Apply the selected interface colours."""
    palette = get_palette(mode)
    variables = ";".join(f"--app-{key.replace('_', '-')}: {value}" for key, value in palette.items())
    st.html("<style>:root {" + variables + ";color-scheme:" + palette["scheme"] + ";}" + """
        [data-testid="stApp"], [data-testid="stAppViewContainer"],
        .st-key-split_workspace, .st-key-controls_panel, .st-key-graph_canvas {
            background-color: var(--app-background) !important;
            color: var(--app-text) !important;
            color-scheme: var(--app-scheme);
        }
        [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"],
        [data-testid="stHeading"], h1, h2, h3, h4, label {
            color: var(--app-text) !important;
        }
        [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
            color: var(--app-muted) !important;
        }
        [role="group"]:has(> [role="combobox"]), [data-testid="stNumberInputContainer"],
        [data-testid="stFileUploaderDropzone"], textarea, input,
        [data-testid="stPopoverBody"], [role="listbox"], [role="option"] {
            background-color: var(--app-surface) !important;
            color: var(--app-text) !important;
            border-color: var(--app-border) !important;
        }
        [role="group"]:has(> [role="combobox"]) svg, [role="option"] *, [data-testid="stNumberInputContainer"] button {
            color: var(--app-text) !important;
        }
        .st-key-split_workspace button,
        [data-testid="stPopoverBody"] button {
            background-color: var(--app-surface) !important;
            color: var(--app-text) !important;
            border-color: var(--app-border) !important;
            box-shadow: none !important;
        }
        .st-key-split_workspace button :is(p, span, svg, [data-testid="stMarkdownContainer"]),
        [data-testid="stPopoverBody"] button :is(p, span, svg, [data-testid="stMarkdownContainer"]) {
            color: inherit !important;
        }
        .st-key-split_workspace button:enabled:hover,
        [data-testid="stPopoverBody"] button:enabled:hover {
            border-color: var(--app-accent) !important;
        }
        .st-key-split_workspace button[kind="primary"] {
            background-color: var(--app-accent) !important;
            color: var(--app-on-accent) !important;
            border-color: var(--app-accent) !important;
        }
        .st-key-split_workspace button[kind="primary"]:enabled:hover {
            background-color: color-mix(in srgb, var(--app-accent) 88%, var(--app-text)) !important;
        }
        /* Selected options: a quiet accent tint, not a solid fill. */
        .st-key-split_workspace button[aria-checked="true"] {
            background-color: color-mix(in srgb, var(--app-accent) 22%, var(--app-surface)) !important;
            color: var(--app-text) !important;
            border-color: color-mix(in srgb, var(--app-accent) 60%, var(--app-border)) !important;
            font-weight: 600;
        }
        .st-key-split_workspace button:disabled,
        [data-testid="stPopoverBody"] button:disabled {
            background-color: var(--app-surface) !important;
            color: var(--app-muted) !important;
            border-color: var(--app-border) !important;
            opacity: 0.55;
        }
        button:focus-visible, input:focus-visible, textarea:focus-visible {
            outline: 2px solid var(--app-accent) !important; outline-offset: 2px;
        }
        [role="group"]:has(> [role="combobox"]):focus-within,
        [data-testid="stNumberInputContainer"]:focus-within {
            border-color: var(--app-accent) !important;
        }
        /* The clear and arrow buttons sit inside the box: no fill, border or corners of their own. */
        .st-key-split_workspace [role="group"]:has(> [role="combobox"]) button {
            background-color: transparent !important; border: 0 !important;
            border-radius: 0 !important; min-height: 0 !important;
        }
        /* The whole box shows focus; the text field's own ring stopped short of the arrow. */
        [role="group"]:has(> [role="combobox"]) input { outline: none !important; }
        /* Streamlit colours alerts and open expanders from the OS light/dark mode.
           Follow the app theme instead so text stays readable. */
        [data-testid="stAlertContainer"] {
            --status: var(--app-accent);
            background-color: color-mix(in srgb, var(--status) 14%, var(--app-background)) !important;
            border-left: 3px solid var(--status);
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { --status: var(--app-success); }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { --status: var(--app-warning); }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { --status: var(--app-error); }
        [data-testid="stAlertContainer"] * { color: var(--app-text) !important; }
        [data-testid="stExpander"] summary {
            background-color: transparent !important; color: var(--app-text) !important;
        }
        [data-testid="stExpander"] summary:hover { background-color: var(--app-surface) !important; }
        [data-testid="stMarkdownContainer"] code {
            background-color: var(--app-surface) !important; color: var(--app-text) !important;
        }
        input::placeholder, textarea::placeholder { color: var(--app-muted) !important; }
        /* Help icons are not filled action buttons. Keep their native geometry. */
        [data-testid="stTooltipIcon"], [data-testid="stTooltipIcon"] button,
        [data-testid="stTooltipIcon"] svg {
            background: transparent !important;
            color: var(--app-text) !important;
            border: 0 !important; box-shadow: none !important; opacity: 1 !important;
        }
        [data-testid="stTooltipContent"] {
            background: var(--app-surface) !important;
            color: var(--app-text) !important;
        }
        [data-testid="stTable"] { color: var(--app-text); }
        [data-testid="stTable"] td, [data-testid="stTable"] th {
            color: var(--app-text); border-color: color-mix(in srgb, var(--app-border) 45%, transparent);
        }
        [data-testid="stTable"] th { background-color: var(--app-surface); font-weight: 600; }
        [data-testid="stProgressBarTrack"] { background-color: var(--app-surface) !important; }
        [data-testid="stProgressBarTrack"] > div { background-color: var(--app-accent) !important; }
    </style>""")
