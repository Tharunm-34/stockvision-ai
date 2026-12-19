"""Manual SMTP email delivery for triggered price alerts."""

import streamlit as st

from core.analytics import send_price_alert_email
from core.config import currency_of, money
from core.data import download_daily
from core.db import read_user_table
from core.styles import render_page_header, render_section

uid = st.session_state.user["id"]

render_page_header(
    "NOTIFICATIONS",
    "📧 Email Price Alert Delivery",
    "Send triggered price alerts using your own SMTP credentials (never stored in the database)",
)

st.markdown("#### Configure `.streamlit/secrets.toml`")
st.code(
    '[email]\nsmtp_host = "smtp.gmail.com"\nsmtp_port = 587\nsender = "your-email@gmail.com"\npassword = "your-16-character-app-password"',
    language="toml",
)
st.caption("For Gmail, use a Google App Password with 2-Step Verification enabled. Environment variables `SMTP_HOST`, `SMTP_PORT`, `SMTP_SENDER`, and `SMTP_PASSWORD` are also supported.")

recipient = st.text_input("Recipient Email Address", key="email_recipient_input").strip()
if st.button("📨 Send Test Email", type="primary"):
    ok, msg = send_price_alert_email(
        recipient,
        "StockVision AI 8.0 — Test Notification",
        "Your StockVision AI SMTP email alert configuration is working.",
    )
    (st.success if ok else st.error)(msg)

render_section("Check Active Alerts")
alerts = read_user_table("alerts", uid)
if alerts.empty:
    st.info("You have no saved alerts. Create alerts on the **Alerts** page first.")
else:
    any_triggered = False
    for _, row in alerts.iterrows():
        if not row["active"]:
            continue
        hist = download_daily(row["symbol"], "5d")
        if hist.empty:
            continue
        px_now = float(hist["Close"].iloc[-1])
        target = float(row["target"])
        hit = px_now >= target if row["direction"] == "Above or equal to" else px_now <= target
        curr = currency_of(row["symbol"])
        if hit:
            any_triggered = True
            if st.button(f"📧 Email alert: {row['symbol']} at {money(px_now, curr)} (target {money(target, curr)})", key=f"send_alert_{row['id']}"):
                ok, msg = send_price_alert_email(
                    recipient,
                    f"StockVision AI Alert: {row['symbol']}",
                    f"{row['symbol']} triggered your alert condition ({row['direction']} {money(target, curr)}).\nLatest downloaded close: {money(px_now, curr)}.\n\nData may be delayed; verify with your broker.",
                )
                (st.success if ok else st.error)(msg)
    if not any_triggered:
        st.info("No active alerts are currently triggered.")

st.warning("Emails are sent on demand when you click the button above. No background scheduler is running.")
