"""Multi-stock normalized performance, volatility, Sharpe, and correlation comparison."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.analytics import calculate_sharpe, max_drawdown_pct
from core.config import ALL_STOCKS
from core.data import download_daily
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "RELATIVE PERFORMANCE",
    "📈 Multi-Stock Comparison",
    "Compare normalized growth of 100, risk-adjusted returns, and return correlation",
)

c1, c2 = st.columns([3, 1])
choices = c1.multiselect(
    "Choose stocks to compare",
    ALL_STOCKS,
    default=["RELIANCE.NS", "TCS.NS", "INFY.NS"],
)
compare_period = c2.selectbox("Period", ["6mo", "1y", "2y", "5y"], index=1)

if st.button("Compare Selected Stocks", type="primary"):
    price_map = {}
    with st.spinner("Downloading comparison series..."):
        for sym in choices:
            hist = download_daily(sym, compare_period)
            if not hist.empty:
                price_map[sym] = hist["Close"]
    if len(price_map) >= 2:
        st.session_state["compare_prices"] = pd.DataFrame(price_map).dropna(how="all")
    else:
        st.warning("Select at least two symbols with available price history.")

if "compare_prices" in st.session_state:
    prices = st.session_state["compare_prices"]
    clean_p = prices.ffill().bfill()
    norm = clean_p / clean_p.iloc[0] * 100

    fig = go.Figure()
    for col in norm.columns:
        fig.add_trace(go.Scatter(x=norm.index, y=norm[col], mode="lines", name=col, line=dict(width=2)))
    fig.add_hline(y=100, line_dash="dot", line_color="#64748b", opacity=0.6)
    apply_chart_theme(fig, height=430, title="Growth of 100 (Normalized)", yaxis_title="Normalized Value")
    st.plotly_chart(fig, width="stretch")

    render_section("Performance & Risk Summary")
    rets = clean_p.pct_change().dropna()
    stats = []
    for sym in norm.columns:
        r = rets[sym]
        stats.append(
            {
                "Stock": sym,
                "Total Return %": round(float(norm[sym].iloc[-1] - 100), 2),
                "Ann. Volatility %": round(float(r.std() * np.sqrt(252) * 100), 2),
                "Sharpe Ratio": round(calculate_sharpe(r), 2),
                "Max Drawdown %": round(max_drawdown_pct(clean_p[sym]), 2),
            }
        )
    st.dataframe(pd.DataFrame(stats).sort_values("Total Return %", ascending=False), width="stretch", hide_index=True)

    render_section("Daily Return Correlation Matrix")
    corr = rets.corr().round(2)
    hm = px.imshow(corr, text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    apply_chart_theme(hm, height=380, title="Return Correlation")
    st.plotly_chart(hm, width="stretch")
    st.caption("Prices are normalized to 100 at the start of the selected window; cross-currency stocks are not FX-converted.")
