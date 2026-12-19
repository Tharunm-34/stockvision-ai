"""Monte Carlo simulation lab with percentile fan bands and outcome histogram."""

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.analytics import monte_carlo
from core.config import money
from core.context import load_ticker_bundle
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "PROBABILISTIC MODELING",
    "🎲 Monte Carlo Simulation Lab",
    "Simulate thousands of random-walk return trajectories derived from historical volatility",
)

bundle = load_ticker_bundle(with_ai=False)
if not bundle:
    st.stop()

symbol = bundle["symbol"]
currency = bundle["currency"]
df = bundle["df"]

c1, c2, c3 = st.columns(3)
investment = c1.number_input(f"Hypothetical Investment ({currency})", min_value=1000.0, value=100_000.0, step=10_000.0)
days = c2.slider("Horizon (Trading Days)", 30, 500, 252)
simulations = c3.slider("Number of Simulations", 100, 2000, 500, step=100)

mc_key = f"mc::{symbol}::{bundle['period']}::{int(investment)}::{days}::{simulations}"
if st.button(f"Run Simulation for {symbol}", type="primary"):
    try:
        st.session_state[mc_key] = monte_carlo(df, investment, days, simulations)
    except ValueError as exc:
        st.error(str(exc))

if mc_key in st.session_state:
    paths = st.session_state[mc_key]
    final = paths[-1]
    median_val = float(np.median(final))
    p5 = float(np.percentile(final, 5))
    p95 = float(np.percentile(final, 95))
    prob_profit = float(np.mean(final > investment) * 100)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Median Outcome", money(median_val, currency), f"{(median_val / investment - 1) * 100:+.1f}%")
    m2.metric("5th Percentile (Downside)", money(p5, currency), f"{(p5 / investment - 1) * 100:+.1f}%")
    m3.metric("95th Percentile (Upside)", money(p95, currency), f"{(p95 / investment - 1) * 100:+.1f}%")
    m4.metric("Probability of Profit", f"{prob_profit:.1f}%", f"{simulations} paths", delta_color="off")

    render_section("Simulated Paths & Percentile Envelope")
    x_days = np.arange(1, paths.shape[0] + 1)
    fig = go.Figure()
    for i in range(min(40, paths.shape[1])):
        fig.add_trace(go.Scatter(x=x_days, y=paths[:, i], mode="lines", line=dict(color="rgba(56,189,248,0.16)", width=1), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=x_days, y=np.percentile(paths, 95, axis=1), name="P95", line=dict(color="#22c55e", width=2, dash="dash")))
    fig.add_trace(go.Scatter(x=x_days, y=np.median(paths, axis=1), name="Median", line=dict(color="#fbbf24", width=2.5)))
    fig.add_trace(go.Scatter(x=x_days, y=np.percentile(paths, 5, axis=1), name="P5", line=dict(color="#ef4444", width=2, dash="dash")))
    fig.add_hline(y=investment, line_dash="dot", line_color="#94a3b8", opacity=0.7)
    apply_chart_theme(fig, height=440, title=f"{symbol} — {simulations} Simulated Trajectories", xaxis_title="Trading Days Forward")
    st.plotly_chart(fig, width="stretch")

    render_section("Terminal Value Distribution")
    hist = px.histogram(x=final, nbins=45, labels={"x": f"Final Value ({currency})"}, color_discrete_sequence=["#14b8a6"])
    hist.add_vline(x=investment, line_dash="dash", line_color="#f59e0b", annotation_text="Initial")
    apply_chart_theme(hist, height=320, title="Distribution of Final Outcomes")
    st.plotly_chart(hist, width="stretch")
    st.caption("Assumes i.i.d. normal daily returns from historical mean & std dev. Illustrative risk tool, not a forecast.")
