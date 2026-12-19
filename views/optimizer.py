"""Historical Markowitz portfolio optimizer (Max Sharpe, Min Vol & Efficient Frontier)."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.analytics import optimize_portfolio
from core.config import ALL_STOCKS
from core.data import download_daily
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "QUANTITATIVE ALLOCATION",
    "🎯 Portfolio Optimizer",
    "Long-only Max-Sharpe & Min-Volatility optimization with efficient frontier visualization",
)

c1, c2 = st.columns([3, 1])
selected = c1.multiselect("Select stocks (India or US)", ALL_STOCKS, default=["RELIANCE.NS", "TCS.NS", "INFY.NS"])
opt_period = c2.selectbox("History", ["1y", "2y", "3y", "5y"], index=1)

if st.button("⚡ Optimize Portfolio", type="primary"):
    if len(selected) < 2:
        st.warning("Select at least two stocks.")
    else:
        prices = {}
        with st.spinner("Downloading price history and solving SLSQP..."):
            for sym in selected:
                stock = download_daily(sym, opt_period)
                if not stock.empty:
                    prices[sym] = stock["Close"]
        if len(prices) < 2:
            st.error("Insufficient price history for selected stocks.")
        else:
            try:
                st.session_state["opt_result"] = optimize_portfolio(pd.DataFrame(prices).dropna())
            except ValueError as exc:
                st.error(str(exc))

if "opt_result" in st.session_state:
    res = st.session_state["opt_result"]
    ms = res["max_sharpe_stats"]
    mv = res["min_vol_stats"]
    weights_df = res["weights"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Max-Sharpe Return", f"{ms['Return %']:.1f}%", "Annualized", delta_color="off")
    m2.metric("Max-Sharpe Volatility", f"{ms['Volatility %']:.1f}%", f"Sharpe {ms['Sharpe']:.2f}", delta_color="off")
    m3.metric("Min-Vol Return", f"{mv['Return %']:.1f}%", "Annualized", delta_color="off")
    m4.metric("Min-Vol Volatility", f"{mv['Volatility %']:.1f}%", f"Sharpe {mv['Sharpe']:.2f}", delta_color="off")

    left, right = st.columns(2)
    with left:
        pie = px.pie(weights_df, names="Stock", values="Max Sharpe %", hole=0.52)
        apply_chart_theme(pie, height=360, title="Max-Sharpe Allocation (%)")
        st.plotly_chart(pie, width="stretch")
    with right:
        frontier = res["frontier"]
        sc = go.Figure()
        sc.add_trace(
            go.Scatter(
                x=frontier["Volatility %"],
                y=frontier["Return %"],
                mode="markers",
                name="Sampled Portfolios",
                marker=dict(size=5, color=frontier["Sharpe"], colorscale="Viridis", opacity=0.65, showscale=True, colorbar=dict(title="Sharpe")),
            )
        )
        sc.add_trace(go.Scatter(x=[ms["Volatility %"]], y=[ms["Return %"]], mode="markers", name="Max Sharpe", marker=dict(size=14, color="#22c55e", symbol="star")))
        sc.add_trace(go.Scatter(x=[mv["Volatility %"]], y=[mv["Return %"]], mode="markers", name="Min Vol", marker=dict(size=13, color="#38bdf8", symbol="diamond")))
        apply_chart_theme(sc, height=360, title="Risk vs Return Frontier", xaxis_title="Annualized Volatility %", yaxis_title="Annualized Return %")
        st.plotly_chart(sc, width="stretch")

    render_section("Optimal Weights Comparison")
    st.dataframe(weights_df.round(2), width="stretch", hide_index=True)
    st.caption("Historical long-only optimization without taxes, slippage, or future-return guarantees.")
