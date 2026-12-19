"""Technical stock screener across Indian and US universes."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.analytics import screen_stock
from core.config import ALL_STOCKS, INDIAN_STOCKS, US_STOCKS
from core.data import download_daily
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "OPPORTUNITY SCANNER",
    "🔎 Technical Stock Screener",
    "Rule-based momentum, trend, RSI, and volume scoring across India & US markets",
)

market = st.radio("Select Universe", ["India", "USA", "Both"], horizontal=True)
universe = INDIAN_STOCKS if market == "India" else US_STOCKS if market == "USA" else ALL_STOCKS

if st.button("🚀 Scan Market", type="primary"):
    results = []
    progress = st.progress(0.0, text="Scanning...")
    for i, sym in enumerate(universe):
        try:
            df = download_daily(sym, "1y")
            res = screen_stock(df, sym)
            if res:
                results.append(res)
        except Exception:
            pass
        progress.progress((i + 1) / len(universe), text=f"Scanned {i + 1}/{len(universe)}: {sym}")
    progress.empty()
    st.session_state["screen_results"] = pd.DataFrame(results)

if "screen_results" in st.session_state and not st.session_state["screen_results"].empty:
    res_df = st.session_state["screen_results"]
    counts = res_df["Signal"].value_counts()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Stocks Scanned", len(res_df))
    c2.metric("Bullish (4–5)", int(counts.get("Bullish", 0)))
    c3.metric("Neutral (2–3)", int(counts.get("Neutral", 0)))
    c4.metric("Bearish (0–1)", int(counts.get("Bearish", 0)))

    f1, f2 = st.columns([2, 1])
    min_score = f1.slider("Minimum Technical Score", 0, 5, 0)
    sig_filter = f2.multiselect("Signal Filter", ["Bullish", "Neutral", "Bearish"], default=["Bullish", "Neutral", "Bearish"])

    filtered = res_df[(res_df["Score"] >= min_score) & (res_df["Signal"].isin(sig_filter))].sort_values(
        ["Score", "1M Return %"], ascending=[False, False]
    )

    render_section("Screener Results")
    st.dataframe(filtered, width="stretch", hide_index=True)

    fig = px.pie(
        res_df,
        names="Signal",
        hole=0.55,
        color="Signal",
        color_discrete_map={"Bullish": "#22c55e", "Neutral": "#f59e0b", "Bearish": "#ef4444"},
    )
    apply_chart_theme(fig, height=320, title="Universe Signal Distribution")
    st.plotly_chart(fig, width="stretch")

    st.download_button(
        "⬇️ Download Screener CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="stockvision_screener.csv",
        mime="text/csv",
    )
    st.caption("Technical scores are screening heuristics (SMA trend, MACD > 0, RSI 40–65, volume > 20D avg), not buy/sell advice.")
