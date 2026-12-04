"""Three workbench palettes, independent of solver and graph-colour categories."""
import streamlit as st

DEFAULT_THEME = "Navy"
PALETTES = {
    "Navy": {"background": "#202A3B", "surface": "#2B374B", "text": "#E5EBF5",
             "muted": "#AFBCD0", "border": "#657893", "accent": "#94B5E5",
             "on_accent": "#17253B", "scheme": "dark"},
    "Light": {"background": "#F5F6F3", "surface": "#E7E2DE", "text": "#2F3A55",
              "muted": "#5C6575", "border": "#9DA6B4", "accent": "#2F3A55",
              "on_accent": "#F5F6F3", "scheme": "light"},
    "Dark": {"background": "#181B21", "surface": "#282E38", "text": "#EDF0F5",
             "muted": "#BAC2D0", "border": "#5D697C", "accent": "#93AFDF",
             "on_accent": "#182235", "scheme": "dark"},
}


def get_palette(mode: str = DEFAULT_THEME) -> dict[str, str]:
    """Return a copy so graph renderers can match appearance without changing it."""
    if mode not in PALETTES:
        raise ValueError("Unknown appearance mode.")
    return dict(PALETTES[mode])


def apply_theme(mode: str = DEFAULT_THEME):
    """Apply session-selected colours to the workspace, controls and overlay menus."""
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
        [data-baseweb="select"] > div, [data-baseweb="input"],
        [data-baseweb="base-input"], [data-testid="stNumberInputContainer"],
        [data-testid="stFileUploaderDropzone"], textarea, input,
        [data-testid="stPopoverBody"], [data-baseweb="popover"] > div,
        [role="listbox"], [role="option"], [data-baseweb="menu"] {
            background-color: var(--app-surface) !important;
            color: var(--app-text) !important;
            border-color: var(--app-border) !important;
        }
        [data-baseweb="select"] span, [data-baseweb="select"] svg,
        [role="option"] *, [data-testid="stNumberInputContainer"] button {
            color: var(--app-text) !important;
        }
        .st-key-split_workspace button,
        [data-testid="stPopoverBody"] button,
        [data-baseweb="popover"] button {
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
            filter: brightness(1.08);
        }
        .st-key-split_workspace button[kind="primary"],
        .st-key-appearance button[data-selected],
        .st-key-appearance button[aria-pressed="true"],
        .st-key-appearance button[kind="segmented_controlActive"] {
            background-color: var(--app-accent) !important;
            color: var(--app-on-accent) !important;
            border-color: var(--app-accent) !important;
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
        [data-baseweb="select"] > div:focus-within,
        [data-testid="stNumberInputContainer"]:focus-within {
            border-color: var(--app-accent) !important;
        }
        [data-baseweb="radio"]:has(input:checked) > div:first-child {
            background-color: var(--app-accent) !important;
        }
        [data-testid="stExpander"] summary { color: var(--app-text) !important; }
        [data-testid="stExpander"] [data-testid="stJson"] {
            background-color: var(--app-surface) !important;
        }
        input::placeholder, textarea::placeholder { color: var(--app-muted) !important; }
        /* Help icons are not filled action buttons. Keep their native geometry. */
        [data-testid="stTooltipIcon"], [data-testid="stTooltipIcon"] button,
        [data-testid="stTooltipIcon"] svg {
            background: transparent !important;
            color: var(--app-text) !important;
            border: 0 !important; box-shadow: none !important; opacity: 1 !important;
        }
        [data-testid="stTooltipIcon"] svg { fill: currentColor; }
        [data-testid="stTooltipContent"] {
            background: var(--app-surface) !important;
            color: var(--app-text) !important;
        }
        [data-testid="stTable"] { color: var(--app-text); }
        [data-testid="stTable"] td, [data-testid="stTable"] th {
            color: var(--app-text); border-color: var(--app-border);
        }
        .graph-divider::after { background: var(--app-border); }
        .graph-divider:focus-visible { outline-color: var(--app-accent); }
    </style>""")
