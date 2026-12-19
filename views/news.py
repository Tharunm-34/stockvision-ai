"""Financial news & VADER headline sentiment with RSS fallback."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.context import get_active_ticker
from core.data import get_news
from core.styles import apply_chart_theme, render_page_header, render_section

active_ticker, _ = get_active_ticker()

render_page_header(
    "SENTIMENT ANALYTICS",
    "📰 Financial News & Sentiment",
    "VADER polarity scoring on live headlines (with automatic Google News RSS fallback)",
)

c1, c2 = st.columns([3, 1])
news_symbol = c1.text_input("Company Symbol", active_ticker, key="news_symbol_input").strip().upper()
c2.write("")
c2.write("")
fetch_clicked = c2.button("Analyze News", type="primary", width="stretch")

# Key news cache by symbol so switching stocks never displays stale headlines
if fetch_clicked or st.session_state.get("news_loaded_for") != news_symbol:
    if fetch_clicked:
        with st.spinner(f"Fetching news for {news_symbol}..."):
            articles, source = get_news(news_symbol)
        st.session_state["news_items"] = articles
        st.session_state["news_source"] = source
        st.session_state["news_loaded_for"] = news_symbol

if st.session_state.get("news_loaded_for") == news_symbol:
    articles = st.session_state.get("news_items", [])
    source = st.session_state.get("news_source", "Unknown")

    if not articles:
        st.warning(f"No headlines could be retrieved for `{news_symbol}` right now (source: {source}).")
    else:
        news_df = pd.DataFrame(articles)
        counts = news_df["Sentiment"].value_counts()
        avg_score = float(news_df["Score"].mean())

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Positive", int(counts.get("Positive", 0)))
        m2.metric("Neutral", int(counts.get("Neutral", 0)))
        m3.metric("Negative", int(counts.get("Negative", 0)))
        m4.metric("Avg Compound", f"{avg_score:+.3f}", source, delta_color="off")

        fig = px.pie(
            news_df,
            names="Sentiment",
            hole=0.55,
            color="Sentiment",
            color_discrete_map={"Positive": "#22c55e", "Neutral": "#94a3b8", "Negative": "#ef4444"},
        )
        apply_chart_theme(fig, height=310, title=f"Headline Sentiment — {news_symbol}")
        st.plotly_chart(fig, width="stretch")

        render_section("Latest Headlines")
        for _, article in news_df.iterrows():
            with st.container(border=True):
                badge = "🟢" if article["Sentiment"] == "Positive" else "🔴" if article["Sentiment"] == "Negative" else "⚪"
                st.markdown(f"{badge} **{article['Headline']}**")
                meta_parts = [str(article["Publisher"]), str(article["Sentiment"]), f"Score {article['Score']:+.2f}"]
                if article.get("Published"):
                    meta_parts.append(str(article["Published"])[:22])
                st.caption(" · ".join(meta_parts))
                link = str(article.get("Link") or "")
                if link.startswith(("https://", "http://")):
                    st.markdown(f"[Read article ↗]({link})")

        st.caption("VADER evaluates headline text polarity only — it does not analyze full article bodies.")
else:
    st.info("Click **Analyze News** to fetch headlines and score sentiment.")
