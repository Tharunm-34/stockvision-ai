"""Portfolio risk analytics using market-value weights and currency-matched benchmark."""

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from core.analytics import risk_metrics
from core.config import benchmark_for, currency_of
from core.data import download_daily
from core.db import read_user_table
from core.styles import apply_chart_theme, render_page_header, render_section

uid = st.session_state.user["id"]

render_page_header(
    "RISK MANAGEMENT",
    "🛡️ Portfolio Risk Analytics",
    "Market-value-weighted volatility, VaR, CVaR, Sharpe, Sortino, beta, and drawdown analysis",
)

holdings = read_user_table("holdings", uid)
if holdings.empty:
    st.info("Add stocks to your **Portfolio** first to analyze portfolio risk.")
    st.stop()

symbols = holdings["symbol"].tolist()
prices = {}
with st.spinner("Downloading 2Y historical prices for risk model..."):
    for sym in symbols:
        stock = download_daily(sym, "2y")
        if not stock.empty:
            prices[sym] = stock["Close"]

if not prices:
    st.warning("Unable to load historical data for your holdings.")
    st.stop()

price_df = pd.DataFrame(prices).dropna()
if len(price_df) < 25:
    st.warning("Not enough overlapping trading days across your holdings to compute risk metrics.")
    st.stop()

# Market-value weights (using latest close, NOT stale purchase cost)
mkt_values = []
for sym in price_df.columns:
    qty = float(holdings.loc[holdings["symbol"] == sym, "quantity"].iloc[0])
    latest_px = float(price_df[sym].iloc[-1])
    mkt_values.append(qty * latest_px)
weights = np.asarray(mkt_values, dtype=float)
if weights.sum() <= 0:
    st.warning("Portfolio market value must be positive.")
    st.stop()
weights = weights / weights.sum()

asset_returns = price_df.pct_change().dropna()
port_returns = asset_returns @ weights
risk = risk_metrics(port_returns)
if not risk:
    st.warning("At least 20 daily return observations are required.")
    st.stop()

curr = currency_of(price_df.columns[0])
bench_sym, bench_name = benchmark_for(curr)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Ann. Volatility", f"{risk['Annualized Volatility']:.2f}%")
m2.metric("Daily VaR (95%)", f"{risk['Daily VaR 95%']:.2f}%")
m3.metric("Daily CVaR (95%)", f"{risk['Daily CVaR 95%']:.2f}%")
m4.metric("Sharpe / Sortino", f"{risk['Sharpe Ratio']:.2f}", f"Sortino {risk['Sortino Ratio']:.2f}", delta_color="off")

b1, b2 = st.columns(2)
b1.metric("Max Drawdown", f"{risk['Max Drawdown %']:.2f}%")

bench = download_daily(bench_sym, "2y")
if not bench.empty:
    aligned = pd.concat(
        [port_returns.rename("port"), bench["Close"].pct_change().rename("bench")],
        axis=1,
    ).dropna()
    if len(aligned) >= 20 and aligned["bench"].var() > 0:
        beta = float(aligned["port"].cov(aligned["bench"]) / aligned["bench"].var())
        b2.metric(f"Portfolio Beta vs {bench_name}", f"{beta:.3f}")

render_section("Historical Portfolio Drawdown")
equity = (1 + port_returns).cumprod()
drawdown = ((equity / equity.cummax()) - 1) * 100
dd_fig = px.area(x=drawdown.index, y=drawdown.values, labels={"x": "Date", "y": "Drawdown %"}, color_discrete_sequence=["#ef4444"])
apply_chart_theme(dd_fig, height=340, title="Portfolio Drawdown (%)")
st.plotly_chart(dd_fig, width="stretch")

if len(price_df.columns) >= 2:
    render_section("Holdings Return Correlation")
    corr = asset_returns.corr().round(2)
    hm = px.imshow(corr, text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    apply_chart_theme(hm, height=360, title="Correlation Matrix")
    st.plotly_chart(hm, width="stretch")

st.caption("Weights are based on current market value. Historical VaR/CVaR do not bound future tail losses.")
