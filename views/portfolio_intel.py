"""Portfolio Intelligence: diversification score (HHI), sector exposure, and performance highlights."""

import plotly.express as px
import streamlit as st

from core.analytics import portfolio_intelligence
from core.data import portfolio_calculation
from core.db import read_user_table
from core.styles import apply_chart_theme, render_page_header, render_section

uid = st.session_state.user["id"]

render_page_header(
    "PORTFOLIO ANALYTICS",
    "💎 Portfolio Intelligence",
    "Concentration diagnostics (HHI), sector exposure, and top/bottom performance attribution",
)

holdings = read_user_table("holdings", uid)
if holdings.empty:
    st.info("Add stocks in the **Portfolio** page first to unlock portfolio intelligence.")
    st.stop()

with st.spinner("Analyzing portfolio structure..."):
    portfolio = portfolio_calculation(holdings)

intel = portfolio_intelligence(portfolio)
if not intel:
    st.warning("Could not compute portfolio metrics.")
    st.stop()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Diversification Score", f"{intel['Diversification Score']:.1f}/100", f"HHI {intel['HHI']:,.0f}", delta_color="off")
m2.metric("Largest Position", f"{intel['Largest Holding %']:.1f}%", intel["Top Stock"], delta_color="off")
m3.metric("Portfolio Return", f"{intel['Total Return %']:+.2f}%")
m4.metric("Best / Worst", intel["Best Performer"], f"Worst: {intel['Worst Performer']}", delta_color="off")

if intel["Largest Holding %"] > 50:
    st.warning(f"Over half of your portfolio value ({intel['Largest Holding %']:.1f}%) sits in **{intel['Top Stock']}**. Consider concentration risk.")
elif intel["Diversification Score"] < 60:
    st.info("Limited diversification under the Herfindahl-Hirschman concentration heuristic.")
else:
    st.success("Your portfolio is reasonably distributed across holdings under the HHI concentration measure.")

left, right = st.columns(2)
with left:
    alloc = px.pie(portfolio, names="Stock", values="Current Value", hole=0.55)
    apply_chart_theme(alloc, height=350, title="Holding Allocation")
    st.plotly_chart(alloc, width="stretch")
with right:
    sec_df = portfolio.groupby("Sector", as_index=False)["Current Value"].sum()
    sec_pie = px.pie(sec_df, names="Sector", values="Current Value", hole=0.55)
    apply_chart_theme(sec_pie, height=350, title="Sector Exposure")
    st.plotly_chart(sec_pie, width="stretch")

render_section("Position Breakdown")
st.dataframe(portfolio.drop(columns=["ID"]), width="stretch", hide_index=True)
st.caption("Diversification score = (1 − HHI) × 100. It measures value concentration only, not return correlation.")
