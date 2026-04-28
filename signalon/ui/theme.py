"""
Custom CSS theme for SignalOn.

Aggressive but warm: deep saturated purple anchors against soft cream
and beige backgrounds. Sharp, confident typography with a strong serif
display face. No decorative emojis or icons.

Color philosophy:
- Background: warm cream (#FBF8F3) for editorial calm
- Surfaces: soft sand (#F2EDE4) for gentle separation
- Primary: deep violet (#5B3FB8) — confident, not soft
- Accent dark: midnight purple (#3A2880) for emphasis
- Text: near-black plum (#2A2235) for sharp contrast
- Muted: dusty mauve (#7A6F84)
"""

import streamlit as st


PALETTE = {
    "bg_primary": "#FBF8F3",
    "bg_secondary": "#F2EDE4",
    "bg_tertiary": "#E8E0D2",
    "violet_50": "#F0EBF9",
    "violet_100": "#DDD0F0",
    "violet_400": "#7A5DD1",
    "violet_500": "#5B3FB8",
    "violet_700": "#3A2880",
    "violet_900": "#1F1448",
    "rose_500": "#B8506B",
    "amber_500": "#C8852B",
    "sage_500": "#5E7048",
    "text_primary": "#2A2235",
    "text_secondary": "#5C4F66",
    "text_muted": "#7A6F84",
    "border_soft": "#E0D6C5",
    "border_medium": "#C9BCA6",
    "border_strong": "#5B3FB8",
}


CUSTOM_CSS = f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@500;600;700;900&family=Inter:wght@400;500;600;700&display=swap');

    .stApp {{
        background-color: {PALETTE['bg_primary']};
        color: {PALETTE['text_primary']};
    }}

    html, body, [class*="css"], .stApp {{
        font-family: 'Inter', -apple-system, sans-serif;
        font-weight: 400;
        color: {PALETTE['text_primary']};
    }}

    h1, h2, h3 {{
        font-family: 'Fraunces', Georgia, serif !important;
        font-weight: 700 !important;
        color: {PALETTE['text_primary']} !important;
        letter-spacing: -0.02em;
    }}

    h1 {{
        font-size: 3rem !important;
        line-height: 1.05;
        font-weight: 900 !important;
    }}
    h2 {{ font-size: 2rem !important; }}
    h3 {{ font-size: 1.375rem !important; }}

    h4, h5, h6 {{
        font-family: 'Inter', sans-serif !important;
        font-weight: 600 !important;
        color: {PALETTE['text_primary']} !important;
    }}

    [data-testid="stSidebar"] {{
        background-color: {PALETTE['bg_secondary']};
        border-right: 2px solid {PALETTE['violet_500']};
    }}

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {{
        color: {PALETTE['violet_700']} !important;
        font-size: 1.75rem !important;
        font-weight: 900 !important;
        letter-spacing: -0.02em;
        margin-bottom: 0;
    }}

    [data-testid="stSidebar"] .stRadio > label {{
        color: {PALETTE['text_secondary']};
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        font-weight: 600;
    }}

    [data-testid="stSidebar"] .stRadio [role="radiogroup"] label {{
        background: transparent;
        padding: 0.6rem 0.875rem;
        border-radius: 6px;
        margin: 2px 0;
        transition: all 0.15s ease;
        font-weight: 500;
    }}

    [data-testid="stSidebar"] .stRadio [role="radiogroup"] label:hover {{
        background: {PALETTE['violet_50']};
        color: {PALETTE['violet_700']};
    }}

    .stButton > button {{
        background: {PALETTE['violet_500']};
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.625rem 1.5rem;
        font-weight: 600;
        font-family: 'Inter', sans-serif;
        font-size: 0.875rem;
        letter-spacing: 0.02em;
        text-transform: uppercase;
        transition: all 0.15s ease;
        box-shadow: 0 2px 0 0 {PALETTE['violet_700']};
    }}

    .stButton > button:hover {{
        background: {PALETTE['violet_700']};
        transform: translateY(1px);
        box-shadow: 0 1px 0 0 {PALETTE['violet_900']};
    }}

    .stButton > button:active {{
        transform: translateY(2px);
        box-shadow: none;
    }}

    [data-testid="stMetric"] {{
        background: white;
        padding: 1.25rem 1.5rem;
        border-radius: 4px;
        border: 1px solid {PALETTE['border_soft']};
        border-left: 4px solid {PALETTE['violet_500']};
    }}

    [data-testid="stMetricLabel"] {{
        color: {PALETTE['text_muted']} !important;
        font-size: 0.7rem !important;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        font-weight: 700;
    }}

    [data-testid="stMetricValue"] {{
        color: {PALETTE['text_primary']} !important;
        font-family: 'Fraunces', Georgia, serif !important;
        font-weight: 700 !important;
        font-size: 2rem !important;
        letter-spacing: -0.02em;
    }}

    .stTextInput > div > div > input,
    .stTextArea textarea {{
        background: white !important;
        border: 1px solid {PALETTE['border_medium']} !important;
        border-radius: 4px !important;
        color: {PALETTE['text_primary']} !important;
        font-family: 'Inter', sans-serif !important;
        font-weight: 500;
    }}

    .stTextInput > div > div > input:focus,
    .stTextArea textarea:focus {{
        border-color: {PALETTE['violet_500']} !important;
        box-shadow: 0 0 0 3px {PALETTE['violet_50']} !important;
    }}

    .stAlert {{
        border-radius: 4px;
        border-left: 4px solid {PALETTE['violet_500']};
        font-family: 'Inter', sans-serif;
        font-weight: 500;
    }}

    div[data-baseweb="notification"][kind="info"] {{
        background: {PALETTE['violet_50']};
        color: {PALETTE['violet_700']};
        border-left-color: {PALETTE['violet_500']};
    }}

    div[data-baseweb="notification"][kind="warning"] {{
        background: #FBF1DC;
        color: #6B4F0E;
        border-left-color: {PALETTE['amber_500']};
    }}

    div[data-baseweb="notification"][kind="success"] {{
        background: #E8F0DC;
        color: {PALETTE['sage_500']};
        border-left-color: {PALETTE['sage_500']};
    }}

    .stCaption, [data-testid="stCaptionContainer"] {{
        color: {PALETTE['text_muted']} !important;
    }}

    hr {{
        border: none;
        border-top: 2px solid {PALETTE['violet_500']};
        margin: 2rem 0;
        width: 60px;
        margin-left: 0;
    }}

    [data-testid="stSpinner"] > div {{
        border-color: {PALETTE['violet_500']} transparent transparent !important;
    }}

    .signal-card {{
        background: white;
        border: 1px solid {PALETTE['border_soft']};
        border-top: 3px solid {PALETTE['violet_500']};
        border-radius: 0 0 6px 6px;
        padding: 1.5rem;
        margin: 0.5rem 0;
        transition: all 0.2s ease;
        height: 100%;
    }}

    .signal-card:hover {{
        border-top-color: {PALETTE['violet_700']};
        transform: translateY(-2px);
        box-shadow: 0 4px 16px rgba(91, 63, 184, 0.12);
    }}

    .signal-number {{
        font-family: 'Fraunces', serif;
        font-size: 0.75rem;
        font-weight: 700;
        color: {PALETTE['violet_500']};
        letter-spacing: 0.15em;
        margin-bottom: 0.75rem;
        text-transform: uppercase;
    }}

    .tagline {{
        font-family: 'Fraunces', Georgia, serif;
        font-size: 1.625rem;
        font-weight: 500;
        color: {PALETTE['text_secondary']};
        line-height: 1.35;
        margin: 0.25rem 0 2rem;
        max-width: 720px;
        letter-spacing: -0.01em;
    }}

    .tagline em {{
        color: {PALETTE['violet_700']};
        font-style: italic;
        font-weight: 600;
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    #MainMenu {{ visibility: hidden; }}
    footer {{ visibility: hidden; }}
</style>
"""


def apply_theme():
    """Inject the SignalOn theme CSS. Call once at the top of app.py."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def signal_card(number: str, title: str, body: str):
    """Render a card for the home page signal trio."""
    st.markdown(
        f"""
        <div class="signal-card">
            <div class="signal-number">Signal {number}</div>
            <h4 style="margin: 0 0 0.625rem; font-family: 'Fraunces', serif;
                       font-weight: 700; font-size: 1.25rem;
                       color: {PALETTE['text_primary']};
                       letter-spacing: -0.01em;">{title}</h4>
            <p style="margin: 0; color: {PALETTE['text_secondary']};
                      font-size: 0.9375rem; line-height: 1.6;">{body}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )