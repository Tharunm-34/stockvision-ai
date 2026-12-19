"""Market data fetching, news sentiment (with RSS fallback), screening, and portfolio pricing."""

import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import streamlit as st
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import yfinance as yf

from core.config import SECTORS, currency_of

_analyzer = SentimentIntensityAnalyzer()


def clean_ohlcv(raw: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Normalize yfinance output to numeric OHLCV DataFrame."""
    if raw is None or raw.empty:
        return pd.DataFrame()

    frame = raw.copy()
    if isinstance(frame.columns, pd.MultiIndex):
        try:
            frame = frame.xs(symbol, axis=1, level=-1)
        except (KeyError, ValueError):
            frame.columns = frame.columns.get_level_values(0)

    cols = ["Open", "High", "Low", "Close", "Volume"]
    if not all(c in frame.columns for c in cols):
        return pd.DataFrame()

    frame = frame[cols].copy()
    for col in cols:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")

    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    frame = frame[~frame.index.duplicated(keep="last")].sort_index()
    return frame


@st.cache_data(ttl=300, show_spinner=False)
def download_daily(symbol: str, period: str = "5y") -> pd.DataFrame:
    """Download adjusted daily OHLCV bars from Yahoo Finance."""
    symbol = symbol.strip().upper()
    if not symbol:
        return pd.DataFrame()
    try:
        raw = yf.download(
            symbol,
            period=period,
            interval="1d",
            auto_adjust=True,
            progress=False,
            threads=False,
        )
        return clean_ohlcv(raw, symbol)
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=120, show_spinner=False)
def download_intraday(symbol: str, period: str, interval: str) -> pd.DataFrame:
    """Download intraday bars converted to IST."""
    symbol = symbol.strip().upper()
    if not symbol:
        return pd.DataFrame()
    try:
        raw = yf.download(
            symbol,
            period=period,
            interval=interval,
            auto_adjust=True,
            progress=False,
            threads=False,
            prepost=False,
        )
        data = clean_ohlcv(raw, symbol)
        if data.empty:
            return data
        if data.index.tz is None:
            data.index = data.index.tz_localize("UTC")
        return data.tz_convert("Asia/Kolkata")
    except Exception:
        return pd.DataFrame()


def market_snapshot(symbol: str) -> dict | None:
    """Return latest daily quote and day-over-day % change."""
    hist = download_daily(symbol, "5d")
    if hist.empty:
        return None
    last = float(hist["Close"].iloc[-1])
    prev = float(hist["Close"].iloc[-2]) if len(hist) > 1 else last
    change_pct = ((last / prev) - 1) * 100 if prev else 0.0
    obs = hist.index[-1]
    return {
        "Symbol": symbol,
        "Price": last,
        "Change %": change_pct,
        "Currency": currency_of(symbol),
        "Observation": obs.strftime("%d %b %Y") if hasattr(obs, "strftime") else str(obs),
    }


def _score_headline(title: str) -> tuple[str, float]:
    score = float(_analyzer.polarity_scores(title)["compound"])
    if score >= 0.05:
        label = "Positive"
    elif score <= -0.05:
        label = "Negative"
    else:
        label = "Neutral"
    return label, score


def _fetch_google_news_rss(symbol: str, limit: int = 12) -> list[dict]:
    """Fallback news fetch via Google News RSS when Yahoo Finance news is unavailable."""
    clean_sym = symbol.replace(".NS", "").replace(".BO", "")
    market_hint = "NSE stock" if symbol.endswith((".NS", ".BO")) else "stock"
    query = urllib.parse.quote(f"{clean_sym} {market_hint}")
    url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    results = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        if not title:
            continue
        source_el = item.find("source")
        publisher = source_el.text.strip() if source_el is not None and source_el.text else "Google News"
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        sentiment, score = _score_headline(title)
        results.append(
            {
                "Headline": title,
                "Publisher": publisher,
                "Sentiment": sentiment,
                "Score": score,
                "Link": link if link.startswith(("https://", "http://")) else "",
                "Published": pub_date,
            }
        )
    return results


@st.cache_data(ttl=900, show_spinner=False)
def get_news(symbol: str) -> tuple[list[dict], str]:
    """Fetch news headlines with VADER sentiment; falls back to Google News RSS."""
    # Primary: Yahoo Finance
    try:
        items = yf.Ticker(symbol).news or []
        results = []
        for item in items:
            content = item.get("content", item) if isinstance(item, dict) else {}
            title = (content.get("title") or "").strip()
            if not title:
                continue
            provider = content.get("provider", {})
            publisher = (
                provider.get("displayName", "Yahoo Finance")
                if isinstance(provider, dict)
                else str(provider or "Yahoo Finance")
            )
            url_obj = content.get("canonicalUrl", {})
            link = (url_obj.get("url") or "") if isinstance(url_obj, dict) else ""
            pub_date = (content.get("pubDate") or "").strip()
            sentiment, score = _score_headline(title)
            results.append(
                {
                    "Headline": title,
                    "Publisher": publisher,
                    "Sentiment": sentiment,
                    "Score": score,
                    "Link": link if link.startswith(("https://", "http://")) else "",
                    "Published": pub_date,
                }
            )
        if results:
            return results, "Yahoo Finance"
    except Exception:
        pass

    # Fallback: Google News RSS
    try:
        rss_results = _fetch_google_news_rss(symbol)
        if rss_results:
            return rss_results, "Google News RSS (fallback)"
    except Exception:
        pass

    return [], "Unavailable"


def portfolio_calculation(holdings: pd.DataFrame) -> pd.DataFrame:
    """Enrich holdings DataFrame with live market prices, P&L, and weights."""
    records = []
    for _, row in holdings.iterrows():
        df = download_daily(row["symbol"], "1y")
        if df.empty:
            continue
        price = float(df["Close"].iloc[-1])
        qty = float(row["quantity"])
        purchase = float(row["avg_price"])
        investment = qty * purchase
        value = qty * price
        records.append(
            {
                "ID": int(row["id"]),
                "Stock": row["symbol"],
                "Sector": SECTORS.get(row["symbol"], "Other"),
                "Quantity": qty,
                "Purchase Price": purchase,
                "Current Price": price,
                "Investment": investment,
                "Current Value": value,
                "Profit/Loss": value - investment,
                "Return %": ((value / investment - 1) * 100) if investment else 0.0,
                "Currency": currency_of(row["symbol"]),
            }
        )
    out = pd.DataFrame(records)
    if not out.empty and out["Current Value"].sum() > 0:
        out["Weight %"] = out["Current Value"] / out["Current Value"].sum() * 100
    return out
