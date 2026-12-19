"""Price Alert Center for creating, toggling, and deleting threshold alerts."""

import streamlit as st

from core.config import currency_of, money
from core.context import get_active_ticker
from core.data import download_daily
from core.db import add_alert, delete_alert, read_user_table, toggle_alert
from core.styles import render_page_header, render_section

uid = st.session_state.user["id"]
active_ticker, _ = get_active_ticker()

render_page_header(
    "PRICE TRIGGERS",
    "🔔 Price Alert Center",
    "Configure target thresholds evaluated against latest downloaded daily closes",
)

with st.form("alert_form"):
    c1, c2, c3 = st.columns(3)
    symbol = c1.text_input("Stock Symbol", active_ticker).strip().upper()
    direction = c2.selectbox("Condition", ["Above or equal to", "Below or equal to"])
    target = c3.number_input("Target Price", min_value=0.01, value=1000.0)
    if st.form_submit_button("🔔 Create Alert", type="primary"):
        if not symbol or download_daily(symbol, "5d").empty:
            st.error(f"Could not validate `{symbol}` on Yahoo Finance.")
        else:
            add_alert(uid, symbol, direction, target)
            st.success(f"Alert created for **{symbol}** ({direction} {money(target, currency_of(symbol))}).")
            st.rerun()

alerts = read_user_table("alerts", uid)
if alerts.empty:
    st.info("No price alerts saved yet.")
    st.stop()

render_section("Configured Alerts")
for _, alert in alerts.iterrows():
    curr = currency_of(alert["symbol"])
    stock = download_daily(alert["symbol"], "5d")
    with st.container(border=True):
        top_l, top_r = st.columns([3, 1])
        top_l.markdown(f"**{alert['symbol']}** — {alert['direction']} **{money(alert['target'], curr)}**")
        if not stock.empty:
            current = float(stock["Close"].iloc[-1])
            hit = current >= float(alert["target"]) if alert["direction"] == "Above or equal to" else current <= float(alert["target"])
            if alert["active"] and hit:
                top_r.success(f"TRIGGERED ({money(current, curr)})")
            elif alert["active"]:
                top_r.info(f"Watching ({money(current, curr)})")
            else:
                top_r.caption("Disabled")
        b1, b2 = st.columns(2)
        lbl = "Pause Alert" if alert["active"] else "Enable Alert"
        if b1.button(lbl, key=f"toggle_alert_{alert['id']}", width="stretch"):
            toggle_alert(uid, alert["id"], not bool(alert["active"]))
            st.rerun()
        if b2.button("🗑️ Delete", key=f"del_alert_{alert['id']}", width="stretch"):
            delete_alert(uid, alert["id"])
            st.rerun()

st.caption("Alerts are evaluated on page load/refresh. For manual SMTP email delivery, visit the Email Alerts page.")
