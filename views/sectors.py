"""Sector performance bar chart and market return treemap."""

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from core.config import SECTORS
from core.data import download_daily
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "SECTOR ROTATION",
    "🌐 Sectors & Heatmap",
    "1-year return performance grouped across major Indian and US equity sectors",
)

period_choice = st.selectbox("Lookback Period", ["3mo", "6mo", "1y", "2y"], index=2)

if st.button("📊 Analyze Sectors", type="primary"):
    records = []
    symbols = list(SECTORS.keys())
    progress = st.progress(0.0, text="Downloading sector constituents...")
    for i, sym in enumerate(symbols):
        stock = download_daily(sym, period_choice)
        if len(stock) >= 2:
            first = float(stock["Close"].iloc[0])
            last = float(stock["Close"].iloc[-1])
            records.append(
                {
                    "Stock": sym,
                    "Sector": SECTORS[sym],
                    "Return %": round(((last / first) - 1) * 100, 2) if first else 0.0,
                }
            )
        progress.progress((i + 1) / len(symbols), text=f"Loaded {i + 1}/{len(symbols)}: {sym}")
    progress.empty()
    st.session_state["sector_results"] = pd.DataFrame(records)
    st.session_state["sector_period"] = period_choice

if "sector_results" in st.session_state and not st.session_state["sector_results"].empty:
    sdf = st.session_state["sector_results"]
    p_lbl = st.session_state.get("sector_period", "1y")
    summary = sdf.groupby("Sector")["Return %"].mean().reset_index().sort_values("Return %", ascending=False)

    best = summary.iloc[0]
    worst = summary.iloc[-1]
    c1, c2, c3 = st.columns(3)
    c1.metric("Top Sector", str(best["Sector"]), f"{best['Return %']:+.2f}%")
    c2.metric("Weakest Sector", str(worst["Sector"]), f"{worst['Return %']:+.2f}%")
    c3.metric("Stocks Analyzed", len(sdf), p_lbl, delta_color="off")

    fig = px.bar(
        summary,
        x="Sector",
        y="Return %",
        color="Return %",
        color_continuous_scale="RdYlGn",
        text=summary["Return %"].map(lambda v: f"{v:+.1f}%"),
    )
    fig.update_traces(textposition="outside")
    apply_chart_theme(fig, height=360, title=f"Average Sector Return ({p_lbl})")
    st.plotly_chart(fig, width="stretch")

    render_section("Constituent Heatmap")
    tm = px.treemap(
        sdf,
        path=["Sector", "Stock"],
        values=np.ones(len(sdf)),
        color="Return %",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
    )
    apply_chart_theme(tm, height=460, title=f"Sector Treemap ({p_lbl})")
    st.plotly_chart(tm, width="stretch")

    st.dataframe(sdf.sort_values("Return %", ascending=False), width="stretch", hide_index=True)
