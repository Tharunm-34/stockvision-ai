"""Live market snapshot across Indian & US benchmark indices and watchlist movers."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.config import INDIAN_STOCKS, MARKET_INDICES, money
from core.data import market_snapshot
from core.db import read_user_table
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "GLOBAL BENCHMARKS",
    "🌍 Live Market Overview",
    "Key Indian & US indices plus daily movers from your watchlist",
    badge_label="SOURCE",
    badge_value="YAHOO FIN",
    badge_sub="Delayed daily close",
)

if st.button("🔄 Refresh Market Snapshot", key="live_refresh"):
    st.cache_data.clear()
    st.rerun()

india_rows, us_rows = [], []
with st.spinner("Fetching global market indices..."):
    for label, meta in MARKET_INDICES.items():
        snap = market_snapshot(meta["symbol"])
        if not snap:
            continue
        row = {
            "Index": label,
            "Symbol": meta["symbol"],
            "Latest": snap["Price"],
            "Change %": snap["Change %"],
            "Observation": snap["Observation"],
        }
        if meta["region"] == "India":
            india_rows.append(row)
        else:
            us_rows.append(row)

if india_rows:
    render_section("India Indices")
    cols = st.columns(len(india_rows))
    for col, row in zip(cols, india_rows):
        col.metric(row["Index"], f"{row['Latest']:,.2f}", f"{row['Change %']:+.2f}%")

if us_rows:
    render_section("US Indices")
    cols = st.columns(len(us_rows))
    for col, row in zip(cols, us_rows):
        col.metric(row["Index"], f"{row['Latest']:,.2f}", f"{row['Change %']:+.2f}%")

all_idx = india_rows + us_rows
if all_idx:
    idx_df = pd.DataFrame(all_idx)
    fig = px.bar(
        idx_df,
        x="Index",
        y="Change %",
        color="Change %",
        color_continuous_scale="RdYlGn",
        text=idx_df["Change %"].map(lambda v: f"{v:+.2f}%"),
    )
    fig.update_traces(textposition="outside")
    apply_chart_theme(fig, height=320, title="Daily Benchmark Change (%)")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(idx_df, width="stretch", hide_index=True)
else:
    st.warning("Index data is temporarily unavailable. Check your internet connection.")

render_section("Watchlist / Popular Movers")
uid = st.session_state.user["id"]
wl = read_user_table("watchlist", uid)
symbols = wl["symbol"].tolist() if not wl.empty else INDIAN_STOCKS[:8]

movers = []
with st.spinner("Loading movers..."):
    for sym in symbols:
        snap = market_snapshot(sym)
        if snap:
            movers.append(
                {
                    "Symbol": sym,
                    "Latest": money(snap["Price"], snap["Currency"]),
                    "Change %": round(snap["Change %"], 2),
                    "Observation": snap["Observation"],
                }
            )

if movers:
    movers_df = pd.DataFrame(movers).sort_values("Change %", ascending=False)
    st.dataframe(movers_df, width="stretch", hide_index=True)
else:
    st.info("No mover data available right now.")
