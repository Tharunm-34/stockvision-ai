"""Unified StockVision AI visual theme and Plotly styling helpers."""

import streamlit as st
import plotly.graph_objects as go


THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
    color-scheme: dark;
    --sv-bg: #060f1c;
    --sv-surface: rgba(13, 29, 48, 0.88);
    --sv-surface-solid: #0d1d30;
    --sv-border: rgba(100, 140, 175, 0.22);
    --sv-accent: #14b8a6;
    --sv-accent-2: #38bdf8;
    --sv-text: #e8f1fa;
    --sv-muted: #93a8be;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse at 12% 0%, rgba(14, 165, 233, 0.12), transparent 36%),
        radial-gradient(ellipse at 88% 12%, rgba(20, 184, 166, 0.10), transparent 34%),
        linear-gradient(145deg, #050b16 0%, #081525 55%, #06101d 100%);
    background-attachment: fixed;
    color: var(--sv-text);
}

.stApp::before {
    content: "";
    position: fixed;
    inset: 0 auto 0 0;
    width: 200%;
    height: 100vh;
    pointer-events: none;
    z-index: 0;
    opacity: 0.22;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 700'%3E%3Cdefs%3E%3ClinearGradient id='line' x1='0' y1='0' x2='1' y2='0'%3E%3Cstop offset='0%25' stop-color='%2300e5c3' stop-opacity='0'/%3E%3Cstop offset='48%25' stop-color='%2300e5c3' stop-opacity='.9'/%3E%3Cstop offset='100%25' stop-color='%2338bdf8' stop-opacity='0'/%3E%3C/linearGradient%3E%3Cfilter id='glow'%3E%3CfeGaussianBlur stdDeviation='5' result='blur'/%3E%3CfeMerge%3E%3CfeMergeNode in='blur'/%3E%3CfeMergeNode in='SourceGraphic'/%3E%3C/feMerge%3E%3C/defs%3E%3Cpath d='M0 430 L100 390 L180 420 L260 300 L340 350 L420 250 L500 290 L580 180 L660 230 L740 150 L820 210 L900 100 L980 160 L1060 80 L1140 140 L1220 60 L1300 120 L1380 40 L1460 100 L1600 20' fill='none' stroke='url(%23line)' stroke-width='3' filter='url(%23glow)'/%3E%3C/svg%3E");
    background-repeat: repeat-x;
    background-size: 1600px 700px;
    animation: svMarketWave 46s linear infinite;
}

@keyframes svMarketWave {
    from { transform: translateX(0); }
    to { transform: translateX(-800px); }
}

@media (prefers-reduced-motion: reduce) {
    .stApp::before { animation: none; }
}

.stApp > header,
.stApp [data-testid="stAppViewContainer"],
.stApp [data-testid="stSidebar"] {
    position: relative;
    z-index: 1;
}

[data-testid="stHeader"] {
    background: rgba(6, 15, 28, 0.78);
    backdrop-filter: blur(8px);
}

[data-testid="stMainBlockContainer"] {
    max-width: 1560px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
}

/* Sidebar & Scrollable Navigation Bar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #071321 0%, #0a192b 100%);
    border-right: 1px solid var(--sv-border);
    min-width: 270px;
    height: 100vh !important;
    max-height: 100vh !important;
}

[data-testid="stSidebarContent"],
[data-testid="stSidebar"] > div:first-child {
    height: 100vh !important;
    max-height: 100vh !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    overscroll-behavior: contain;
    scrollbar-width: thin;
    scrollbar-color: #3b5c78 #071321;
}

[data-testid="stSidebarNav"] {
    max-height: 52vh !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    overscroll-behavior: contain;
    padding-top: 0.5rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid var(--sv-border);
    scrollbar-width: thin;
    scrollbar-color: #2dd4bf #071321;
}

[data-testid="stSidebarNavItems"] {
    max-height: none !important;
    overflow: visible !important;
    padding-bottom: 0.5rem;
}

[data-testid="stSidebarUserContent"] {
    overflow: visible !important;
    padding-top: 0.85rem !important;
    padding-bottom: 1.5rem !important;
}

[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
    border-radius: 10px;
    margin: 2px 6px;
    transition: background 0.18s ease, border-color 0.18s ease;
    border: 1px solid transparent;
}

[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
    background: rgba(56, 189, 248, 0.10);
}

[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {
    background: linear-gradient(100deg, rgba(14, 165, 233, 0.22), rgba(20, 184, 166, 0.12));
    border-color: rgba(56, 189, 248, 0.35);
    border-left: 3px solid var(--sv-accent-2);
}

[data-testid="stSidebar"] *::-webkit-scrollbar { width: 7px; }
[data-testid="stSidebar"] *::-webkit-scrollbar-track { background: #071321; }
[data-testid="stSidebar"] *::-webkit-scrollbar-thumb {
    background: #335470;
    border-radius: 10px;
}
[data-testid="stSidebar"] *::-webkit-scrollbar-thumb:hover {
    background: #14b8a6;
}

/* Hero & Section headers */
.sv-hero {
    position: relative;
    overflow: hidden;
    background: linear-gradient(115deg, rgba(12, 39, 57, 0.96), rgba(13, 31, 52, 0.95) 55%, rgba(9, 45, 48, 0.94));
    border: 1px solid rgba(56, 189, 248, 0.25);
    border-radius: 20px;
    padding: 26px 30px;
    margin-bottom: 1.25rem;
    box-shadow: 0 16px 48px rgba(0, 0, 0, 0.22);
}

.sv-hero::after {
    content: "";
    position: absolute;
    width: 240px;
    height: 240px;
    right: -70px;
    top: -120px;
    border-radius: 50%;
    border: 1px solid rgba(45, 212, 191, 0.20);
    box-shadow: 0 0 0 26px rgba(45, 212, 191, 0.03), 0 0 0 54px rgba(45, 212, 191, 0.015);
    pointer-events: none;
}

.sv-eyebrow {
    font-size: 11px;
    letter-spacing: 2px;
    color: #5eead4;
    font-weight: 800;
    text-transform: uppercase;
    margin-bottom: 6px;
}

.sv-hero h1 {
    color: #f0f9ff;
    font-size: 32px;
    font-weight: 800;
    letter-spacing: -0.9px;
    margin: 0;
}

.sv-hero p {
    color: #a9bdcf;
    margin: 6px 0 0;
    font-size: 14px;
}

.sv-badge {
    background: rgba(7, 18, 31, 0.55);
    border: 1px solid rgba(94, 234, 212, 0.28);
    border-radius: 13px;
    padding: 11px 16px;
    min-width: 140px;
    text-align: left;
}

.sv-section {
    color: #e6f4ff;
    font-size: 19px;
    font-weight: 700;
    letter-spacing: -0.3px;
    margin: 22px 0 10px;
    padding-left: 12px;
    border-left: 3px solid #2dd4bf;
}

.sv-brand-box {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 4px 4px 12px;
}

.sv-brand-icon {
    background: linear-gradient(135deg, #3b82f6, #14b8a6);
    width: 44px;
    height: 44px;
    border-radius: 13px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    flex-shrink: 0;
}

.sv-user-card {
    background: rgba(18, 39, 61, 0.65);
    border: 1px solid var(--sv-border);
    border-radius: 12px;
    padding: 10px 12px;
    margin: 6px 0 10px;
}

.sv-auth-card {
    background: rgba(11, 25, 42, 0.90);
    border: 1px solid rgba(56, 189, 248, 0.24);
    border-radius: 20px;
    padding: 26px 28px;
    box-shadow: 0 22px 60px rgba(0, 0, 0, 0.35);
}

.sv-footer {
    text-align: center;
    margin-top: 2.5rem;
    padding: 18px 20px;
    border-top: 1px solid var(--sv-border);
    color: var(--sv-muted);
    font-size: 12px;
}

/* Metrics & containers */
[data-testid="stMetric"] {
    background: linear-gradient(145deg, rgba(18, 39, 61, 0.94), rgba(11, 27, 45, 0.94));
    border: 1px solid var(--sv-border);
    border-radius: 15px;
    padding: 15px 17px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.14);
}

[data-testid="stMetricLabel"] { color: #9fb3c8; font-size: 12px; }
[data-testid="stMetricValue"] { color: #f1f7fc; font-weight: 750; }

div[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: var(--sv-border) !important;
    border-radius: 15px !important;
    background: rgba(13, 29, 46, 0.50);
}

/* Buttons */
.stButton button,
.stDownloadButton button,
[data-testid="stFormSubmitButton"] button {
    border: 1px solid rgba(45, 212, 191, 0.30);
    border-radius: 10px;
    min-height: 40px;
    background: linear-gradient(100deg, #0f9f83, #087e91);
    color: #ffffff;
    font-weight: 650;
    transition: transform 0.14s ease, filter 0.14s ease;
}

.stButton button:hover,
.stDownloadButton button:hover,
[data-testid="stFormSubmitButton"] button:hover {
    filter: brightness(1.12);
    transform: translateY(-1px);
    color: #ffffff;
}

.stTextInput input,
.stNumberInput input,
.stSelectbox [data-baseweb="select"],
.stMultiSelect [data-baseweb="select"],
.stTextArea textarea {
    background: #0b1b2d !important;
    border-color: #29445d !important;
    border-radius: 10px !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--sv-border);
    border-radius: 12px;
    overflow: hidden;
}

[data-testid="stPlotlyChart"] {
    background: rgba(11, 25, 42, 0.55);
    border: 1px solid rgba(100, 140, 175, 0.18);
    border-radius: 14px;
    padding: 6px;
}

.stAlert { border-radius: 12px; }
hr { border-color: var(--sv-border); }

@media (max-width: 768px) {
    [data-testid="stMainBlockContainer"] { padding: 1rem 0.75rem 2rem; }
    .sv-hero { padding: 20px 18px; border-radius: 16px; }
    .sv-hero h1 { font-size: 25px; }
}
</style>
"""


def inject_theme() -> None:
    """Inject the unified StockVision AI stylesheet."""
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def render_page_header(eyebrow: str, title: str, subtitle: str, badge_label: str = "EDITION", badge_value: str = "VERSION 8.0", badge_sub: str = "AI Intelligence") -> None:
    """Render a compact, consistent page hero header."""
    st.html(f"""
    <div class="sv-hero">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:18px;flex-wrap:wrap;position:relative;z-index:1;">
        <div>
          <div class="sv-eyebrow">{eyebrow}</div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        <div class="sv-badge">
          <div style="color:#8fa9bd;font-size:10px;letter-spacing:1.2px;">{badge_label}</div>
          <div style="color:#5eead4;font-size:18px;font-weight:800;margin-top:2px;">{badge_value}</div>
          <div style="color:#9fb4c7;font-size:11px;">{badge_sub}</div>
        </div>
      </div>
    </div>
    """)


def render_section(title: str) -> None:
    """Render a styled section subheading."""
    st.markdown(f'<div class="sv-section">{title}</div>', unsafe_allow_html=True)


def apply_chart_theme(fig: go.Figure, height: int = 430, title: str | None = None, xaxis_title: str | None = None, yaxis_title: str | None = None) -> go.Figure:
    """Apply consistent dark glass styling to any Plotly figure."""
    layout = dict(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(11,25,42,0.55)",
        font=dict(family="DM Sans, sans-serif", color="#dbe7f3"),
        margin=dict(l=40, r=24, t=50 if title else 28, b=36),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    if title:
        layout["title"] = dict(text=title, font=dict(size=15, color="#e8f1fa"))
    if xaxis_title:
        layout["xaxis_title"] = xaxis_title
    if yaxis_title:
        layout["yaxis_title"] = yaxis_title
    fig.update_layout(**layout)
    fig.update_xaxes(gridcolor="rgba(148,163,184,0.10)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.12)", zeroline=False)
    return fig
