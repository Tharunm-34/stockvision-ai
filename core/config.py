"""Application configuration, constants, and formatting helpers."""

from zoneinfo import ZoneInfo

APP_NAME = "StockVision AI"
APP_VERSION = "8.0"
APP_TITLE = f"{APP_NAME} {APP_VERSION}"
DB_PATH = "stockvision_final.db"
IST = ZoneInfo("Asia/Kolkata")

FEATURES = [
    "Close",
    "Volume",
    "Return",
    "SMA5",
    "SMA10",
    "SMA20",
    "EMA12",
    "EMA26",
    "RSI",
    "MACD",
    "Volatility",
]

INDIAN_STOCKS = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "SBIN.NS",
    "ITC.NS",
    "LT.NS",
    "BHARTIARTL.NS",
    "TATAMOTORS.NS",
    "WIPRO.NS",
    "AXISBANK.NS",
    "SUNPHARMA.NS",
    "MARUTI.NS",
]

US_STOCKS = [
    "AAPL",
    "MSFT",
    "GOOGL",
    "AMZN",
    "NVDA",
    "META",
    "TSLA",
    "NFLX",
]

ALL_STOCKS = sorted(set(INDIAN_STOCKS + US_STOCKS))

MARKET_INDICES = {
    "NIFTY 50": {"symbol": "^NSEI", "region": "India"},
    "SENSEX": {"symbol": "^BSESN", "region": "India"},
    "NIFTY BANK": {"symbol": "^NSEBANK", "region": "India"},
    "NASDAQ": {"symbol": "^IXIC", "region": "USA"},
    "S&P 500": {"symbol": "^GSPC", "region": "USA"},
    "DOW JONES": {"symbol": "^DJI", "region": "USA"},
}

SECTORS = {
    "RELIANCE.NS": "Energy",
    "ONGC.NS": "Energy",
    "TCS.NS": "IT",
    "INFY.NS": "IT",
    "WIPRO.NS": "IT",
    "HDFCBANK.NS": "Banking",
    "ICICIBANK.NS": "Banking",
    "SBIN.NS": "Banking",
    "AXISBANK.NS": "Banking",
    "ITC.NS": "FMCG",
    "HINDUNILVR.NS": "FMCG",
    "SUNPHARMA.NS": "Pharma",
    "CIPLA.NS": "Pharma",
    "LT.NS": "Infrastructure",
    "MARUTI.NS": "Automobile",
    "TATAMOTORS.NS": "Automobile",
    "BHARTIARTL.NS": "Telecom",
    "AAPL": "Technology",
    "MSFT": "Technology",
    "GOOGL": "Technology",
    "NVDA": "Technology",
    "META": "Technology",
    "NFLX": "Communication",
    "AMZN": "Consumer",
    "TSLA": "Automobile",
}


def currency_of(symbol: str) -> str:
    """Return INR for Indian exchange suffixes, otherwise USD."""
    return "INR" if symbol.upper().endswith((".NS", ".BO")) else "USD"


def currency_symbol(currency: str) -> str:
    """Return currency glyph for INR/USD."""
    return "₹" if currency == "INR" else "$"


def money(value: float, currency: str) -> str:
    """Format numeric value as currency string."""
    return f"{currency_symbol(currency)}{float(value):,.2f}"


def benchmark_for(currency: str) -> tuple[str, str]:
    """Return (symbol, label) benchmark matched to portfolio currency."""
    if currency == "INR":
        return "^NSEI", "NIFTY 50"
    return "^GSPC", "S&P 500"
