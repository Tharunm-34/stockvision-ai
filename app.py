"""StockVision AI 8.0 — Modular multi-page Streamlit entry point."""

import streamlit as st

from core.config import APP_NAME, APP_TITLE, APP_VERSION
from core.db import authenticate, init_db, log_activity, register_user
from core.styles import inject_theme

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()
init_db()

if "user" not in st.session_state:
    st.session_state.user = None
if "active_ticker" not in st.session_state:
    st.session_state.active_ticker = "RELIANCE.NS"
if "active_period" not in st.session_state:
    st.session_state.active_period = "5y"


# ------------------------------------------------------------------
# Authentication Screen
# ------------------------------------------------------------------

def render_auth_screen() -> None:
    _, center, _ = st.columns([1, 1.5, 1])
    with center:
        st.html(f"""
        <div class="sv-hero" style="text-align:center;margin-top:2rem;">
          <div class="sv-eyebrow">FINANCIAL INTELLIGENCE PLATFORM</div>
          <h1 style="font-size:38px;">📈 {APP_TITLE}</h1>
          <p>AI forecasting · Portfolio intelligence · Risk analytics · Market screening</p>
        </div>
        """)

        with st.container(border=True):
            login_tab, register_tab = st.tabs(["🔐 Login", "✨ Create Account"])

            with login_tab:
                with st.form("login_form"):
                    username = st.text_input("Username", placeholder="Enter your username")
                    password = st.text_input("Password", type="password", placeholder="Enter your password")
                    submit = st.form_submit_button("Sign In", type="primary", width="stretch")
                    if submit:
                        user = authenticate(username, password)
                        if user:
                            st.session_state.user = user
                            log_activity(user["id"], "Login")
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")

            with register_tab:
                with st.form("register_form"):
                    new_username = st.text_input("Choose Username", placeholder="3–32 chars (a-z, 0-9, ., _, -)")
                    new_password = st.text_input("Create Password", type="password", placeholder="Minimum 8 characters")
                    confirm_password = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
                    submit = st.form_submit_button("Create Account", type="primary", width="stretch")
                    if submit:
                        if new_password != confirm_password:
                            st.error("Passwords do not match.")
                        else:
                            ok, msg = register_user(new_username, new_password)
                            (st.success if ok else st.error)(msg)

        st.caption(f"© 2026 {APP_NAME} · Educational analytics platform, not investment advice.")


if st.session_state.user is None:
    render_auth_screen()
    st.stop()


# ------------------------------------------------------------------
# Authenticated Shell & Grouped Navigation
# ------------------------------------------------------------------

USER = st.session_state.user
UID = USER["id"]

pages = {
    "Markets": [
        st.Page("views/overview.py", title="Overview", icon="📊", default=True),
        st.Page("views/live_market.py", title="Live Market", icon="🌍"),
        st.Page("views/intraday.py", title="Intraday", icon="⏱️"),
        st.Page("views/compare.py", title="Stock Compare", icon="📈"),
        st.Page("views/screener.py", title="Screener", icon="🔎"),
        st.Page("views/sectors.py", title="Sectors", icon="🌐"),
        st.Page("views/news.py", title="News & Sentiment", icon="📰"),
    ],
    "AI & Quant": [
        st.Page("views/ai_lab.py", title="AI Lab", icon="🤖"),
        st.Page("views/deep_learning.py", title="Deep Learning", icon="🧠"),
        st.Page("views/monte_carlo.py", title="Monte Carlo", icon="🎲"),
        st.Page("views/backtesting.py", title="Backtesting", icon="🧪"),
    ],
    "Portfolio & Risk": [
        st.Page("views/portfolio.py", title="Portfolio", icon="💼"),
        st.Page("views/portfolio_intel.py", title="Portfolio Intel", icon="💎"),
        st.Page("views/risk.py", title="Risk Analytics", icon="🛡️"),
        st.Page("views/optimizer.py", title="Optimizer", icon="🎯"),
        st.Page("views/watchlist.py", title="Watchlist", icon="⭐"),
        st.Page("views/alerts.py", title="Price Alerts", icon="🔔"),
        st.Page("views/email_alerts.py", title="Email Alerts", icon="📧"),
    ],
    "System": [
        st.Page("views/reports.py", title="Reports & PDF", icon="📄"),
        st.Page("views/admin.py", title="Admin", icon="⚙️"),
    ],
}

with st.sidebar:
    st.markdown(
        f"""
        <div class="sv-brand-box">
          <div class="sv-brand-icon">📈</div>
          <div>
            <div style="color:#e8f1fa;font-size:19px;font-weight:800;line-height:1.15;">{APP_NAME}</div>
            <div style="color:#7f96ad;font-size:11px;">Version {APP_VERSION} · Intelligence</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("MARKET SETTINGS")
    ticker_val = st.text_input("Stock Symbol", value=st.session_state.active_ticker, key="sidebar_ticker").strip().upper()
    period_options = ["1y", "2y", "5y", "10y"]
    period_idx = period_options.index(st.session_state.active_period) if st.session_state.active_period in period_options else 2
    period_val = st.selectbox("Historical Period", period_options, index=period_idx, key="sidebar_period")

    st.session_state.active_ticker = ticker_val
    st.session_state.active_period = period_val

    if st.button("🔄 Refresh Market Data", width="stretch"):
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()

    st.caption("Indian market times are shown in IST.")
    st.markdown("---")

nav = st.navigation(pages, position="sidebar", expanded=True)

with st.sidebar:
    st.markdown("---")
    st.markdown(
        f"""
        <div class="sv-user-card">
          <div style="color:#e8f1fa;font-weight:700;font-size:14px;">👤 {USER['username']}</div>
          <div style="color:#7f96ad;font-size:11px;margin-top:2px;">{USER['role'].upper()} ACCOUNT</div>
          <div style="color:#22c55e;font-size:11px;margin-top:8px;">● StockVision Online</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("🚪 Logout", width="stretch"):
        log_activity(UID, "Logout")
        st.session_state.user = None
        st.rerun()

nav.run()

st.html(f"""
<div class="sv-footer">
  <strong style="color:#5eead4;">📈 {APP_TITLE}</strong> · Python · Streamlit · Scikit-learn · Plotly · SQLite · Yahoo Finance · SciPy<br>
  Educational analytics project only. Not financial advice or a guarantee of future returns. · © 2026 {APP_NAME}
</div>
""")
