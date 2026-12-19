"""Personal stock watchlist with currency-formatted prices and 5D changes."""

import pandas as pd
import streamlit as st

from core.config import currency_of, money
from core.data import download_daily
from core.db import add_watchlist, read_user_table, remove_watchlist
from core.styles import render_page_header, render_section

uid = st.session_state.user["id"]

render_page_header(
    "MARKET TRACKING",
    "⭐ Personal Smart Watchlist",
    "Save stocks you follow and monitor their latest prices and 5-day momentum",
)

with st.form("watch_form"):
    c1, c2 = st.columns([3, 1])
    symbol = c1.text_input("Add Stock Symbol", "TCS.NS").strip().upper()
    c2.write("")
    c2.write("")
    add_clicked = c2.form_submit_button("➕ Add Stock", type="primary", width="stretch")
    if add_clicked:
        if not symbol or download_daily(symbol, "5d").empty:
            st.error(f"Could not validate `{symbol}` on Yahoo Finance.")
        else:
            add_watchlist(uid, symbol)
            st.success(f"Added **{symbol}** to watchlist.")
            st.rerun()

watchlist = read_user_table("watchlist", uid)
if watchlist.empty:
    st.info("Your watchlist is empty. Add symbols like `TCS.NS`, `INFY.NS`, or `NVDA` above.")
    st.stop()

records = []
with st.spinner("Refreshing watchlist quotes..."):
    for _, row in watchlist.iterrows():
        stock = download_daily(row["symbol"], "5d")
        if stock.empty:
            continue
        first = float(stock["Close"].iloc[0])
        last = float(stock["Close"].iloc[-1])
        curr = currency_of(row["symbol"])
        records.append(
            {
                "ID": int(row["id"]),
                "Stock": row["symbol"],
                "Latest Price": money(last, curr),
                "5D Change %": round(((last / first) - 1) * 100, 2) if first else 0.0,
                "Currency": curr,
            }
        )

if not records:
    st.warning("Could not fetch quotes for watchlist stocks right now.")
    st.stop()

watch_df = pd.DataFrame(records)
render_section("Saved Stocks")
st.dataframe(watch_df.drop(columns=["ID"]), width="stretch", hide_index=True)

r1, r2 = st.columns([2, 1])
selected_id = r1.selectbox(
    "Remove Stock",
    watch_df["ID"].tolist(),
    format_func=lambda x: str(watch_df.loc[watch_df["ID"] == x, "Stock"].iloc[0]),
)
r2.write("")
r2.write("")
if r2.button("🗑️ Remove", width="stretch"):
    remove_watchlist(uid, selected_id)
    st.rerun()
