"""Shared dark/gold visual theme for the Streamlit dashboard.

Matches the portfolio site's palette: near-black background, warm gold accent,
thin hairline borders, with subtle fade-in animation on content load.
"""
from __future__ import annotations

BG = "#0A0A0A"
SURFACE = "#131313"
ACCENT = "#C6A15B"
TEXT = "#F2EFE9"
TEXT_MUTED = "#9C9791"
BORDER = "rgba(255,255,255,0.14)"

THEME_CSS = f"""
<style>
@keyframes fadeInUp {{
    from {{ opacity: 0; transform: translateY(16px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

.stApp {{ background-color: {BG}; }}
[data-testid="stHeader"] {{ background-color: transparent; }}
[data-testid="stSidebar"] {{
    background-color: #050505;
    border-right: 1px solid {BORDER};
}}
[data-testid="stSidebar"] * {{ color: {TEXT} !important; }}

.block-container {{ animation: fadeInUp 0.6s ease-out; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ animation: fadeInUp 0.5s ease-out; }}

h1, h2, h3 {{ color: {TEXT} !important; font-weight: 500 !important; }}
p, span, label, .stMarkdown, .stCaption {{ color: #E5E2DC; }}

.stButton > button {{
    background-color: transparent;
    color: {ACCENT};
    border: 1px solid {ACCENT};
    border-radius: 2px;
    transition: all 0.3s ease;
}}
.stButton > button:hover {{
    background-color: {ACCENT};
    color: {BG};
}}

[data-testid="stExpander"] {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    animation: fadeInUp 0.4s ease-out;
}}
[data-testid="stAlert"] {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
}}
input, textarea, select, [data-baseweb="select"] > div {{
    background-color: {SURFACE} !important;
    color: {TEXT} !important;
    border-color: {BORDER} !important;
}}
[data-testid="stMarkdownContainer"] strong {{ color: {ACCENT}; }}
hr {{ border-color: {BORDER} !important; }}
</style>
"""
