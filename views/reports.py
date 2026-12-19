"""Reports & Downloads: prediction tables, CSV exports, and persistent v8.0 PDF reports."""

import numpy as np
import pandas as pd
import streamlit as st

from core.analytics import generate_pdf
from core.config import money
from core.context import load_ticker_bundle
from core.styles import render_page_header, render_section

render_page_header(
    "EXPORT CENTER",
    "📄 Reports & Downloads",
    "Export historical prices, ML holdout predictions, and formatted StockVision AI 8.0 PDF reports",
)

bundle = load_ticker_bundle(with_ai=True)
if not bundle:
    st.stop()

symbol = bundle["symbol"]
currency = bundle["currency"]
df = bundle["df"]
ai = bundle["ai"]

c1, c2, c3 = st.columns(3)
c1.metric("Latest Close", money(bundle["latest_price"], currency))
c2.metric("Estimated Next Close", money(bundle["next_price"], currency))
c3.metric("Selected Model", ai["name"])

render_section("Holdout Prediction Report")
pred_df = pd.DataFrame(
    {
        "Date": ai["y_test"].index,
        "Actual": ai["y_test"].values,
        "Predicted": ai["predictions"],
    }
)
pred_df["Absolute Error"] = np.abs(pred_df["Actual"] - pred_df["Predicted"])
st.dataframe(pred_df.tail(30), width="stretch", hide_index=True)

dl1, dl2 = st.columns(2)
dl1.download_button(
    "⬇️ Download Prediction CSV",
    data=pred_df.to_csv(index=False).encode("utf-8"),
    file_name=f"{symbol}_predictions.csv",
    mime="text/csv",
    width="stretch",
)
dl2.download_button(
    "⬇️ Download Historical OHLCV CSV",
    data=df.to_csv().encode("utf-8"),
    file_name=f"{symbol}_historical.csv",
    mime="text/csv",
    width="stretch",
)

render_section("PDF Financial Report (StockVision AI 8.0)")
pdf_key = f"pdf_bytes::{symbol}::{bundle['period']}"
if st.button(f"📝 Generate PDF Report for {symbol}", type="primary"):
    st.session_state[pdf_key] = generate_pdf(
        symbol,
        currency,
        bundle["latest_price"],
        bundle["next_price"],
        ai,
        bundle["latest"],
    )

if pdf_key in st.session_state:
    st.success("PDF report ready!")
    st.download_button(
        "⬇️ Download PDF Report",
        data=st.session_state[pdf_key],
        file_name=f"{symbol}_StockVision_AI_8_Report.pdf",
        mime="application/pdf",
    )

render_section("Model Evaluation Summary")
st.dataframe(
    pd.DataFrame([{"Metric": k, "Value": round(v, 4)} for k, v in ai["metrics"].items()]),
    width="stretch",
    hide_index=True,
)
