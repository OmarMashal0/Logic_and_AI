"""Three workbench palettes, independent of solver and graph-colour categories."""
import streamlit as st

DEFAULT_THEME = "Navy"
PALETTES = {
    "Navy": {"background": "#2F3A55", "surface": "#3D4962", "text": "#F1F3F7",
             "muted": "#C5CEDD", "border": "#71809A", "accent": "#ADC5F0",
             "on_accent": "#26324A", "scheme": "dark"},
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
            background: var(--app-background) !important;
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
        [data-testid="stButton"] button, [data-testid="stDownloadButton"] button,
        [data-testid="stPopover"] button {
            background: var(--app-surface);
            color: var(--app-text);
            border-color: var(--app-border);
        }
        [data-testid="stButton"] button[kind="primary"] {
            background: var(--app-accent); color: var(--app-on-accent);
        }
        [data-testid="stButton"] button[kind="primary"] p {
            color: var(--app-on-accent) !important;
        }
        button:disabled { opacity: 0.5; }
        button:focus-visible, input:focus-visible, textarea:focus-visible {
            outline: 2px solid var(--app-accent); outline-offset: 2px;
        }
        [data-testid="stTable"] { color: var(--app-text); }
        [data-testid="stTable"] td, [data-testid="stTable"] th {
            color: var(--app-text); border-color: var(--app-border);
        }
        .graph-divider::after { background: var(--app-border); }
        .graph-divider:focus-visible { outline-color: var(--app-accent); }
    </style>""")
