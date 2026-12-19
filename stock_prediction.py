"""Standalone CLI Random Forest stock price prediction script."""

import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def main() -> None:
    ticker = (sys.argv[1] if len(sys.argv) > 1 else input("Enter stock symbol (RELIANCE.NS / TCS.NS / AAPL): ")).strip().upper()
    if not ticker:
        print("No stock symbol provided.")
        return

    try:
        data = yf.download(ticker, period="5y", auto_adjust=True, progress=False)
    except Exception as exc:
        print(f"Download failed for {ticker}: {exc}")
        return

    if data is None or data.empty:
        print("No stock data found. Check the stock symbol.")
        return

    if isinstance(data.columns, pd.MultiIndex):
        try:
            data = data.xs(ticker, axis=1, level=-1)
        except (KeyError, ValueError):
            data.columns = data.columns.get_level_values(0)

    data = data[["Close", "Volume"]].copy()
    data["Return"] = data["Close"].pct_change()
    data["SMA_5"] = data["Close"].rolling(5).mean()
    data["SMA_10"] = data["Close"].rolling(10).mean()
    data["SMA_20"] = data["Close"].rolling(20).mean()
    data["Volatility"] = data["Return"].rolling(10).std()
    data["Volume_Change"] = data["Volume"].pct_change()

    delta = data["Close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    data["RSI"] = 100 - (100 / (1 + rs))
    data["Target"] = data["Close"].shift(-1)

    features = [
        "Close", "Volume", "Return", "SMA_5", "SMA_10",
        "SMA_20", "Volatility", "Volume_Change", "RSI",
    ]
    data = data.replace([np.inf, -np.inf], np.nan)
    clean_data = data.dropna(subset=features + ["Target"]).copy()

    X = clean_data[features]
    y = clean_data["Target"]
    if len(X) < 100:
        print("Not enough historical data (minimum 100 trading days required).")
        return

    split = int(len(X) * 0.8)
    X_train, X_test = X.iloc[:split], X.iloc[split:]
    y_train, y_test = y.iloc[:split], y.iloc[split:]

    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = float(np.sqrt(mean_squared_error(y_test, predictions)))
    r2 = r2_score(y_test, predictions)

    print("\n----- STOCK PRICE PREDICTION -----")
    print("Stock:", ticker)
    print("Actual Price:", round(float(y_test.iloc[-1]), 2))
    print("Predicted Price:", round(float(predictions[-1]), 2))

    print("\n----- MODEL PERFORMANCE -----")
    print("MAE:", round(mae, 2))
    print("RMSE:", round(rmse, 2))
    print("R2 Score:", round(r2, 4))

    latest_data = data[features].dropna().iloc[[-1]]
    next_price = float(model.predict(latest_data)[0])
    print("\nNext Trading Day Predicted Price:", round(next_price, 2))

    plt.figure(figsize=(12, 6))
    plt.plot(y_test.index, y_test.values, label="Actual Price")
    plt.plot(y_test.index, predictions, label="Predicted Price")
    plt.title(f"{ticker} — Stock Market Price Prediction")
    plt.xlabel("Date")
    plt.ylabel("Stock Price")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()

    importance = pd.Series(model.feature_importances_, index=features).sort_values()
    importance.plot(kind="barh", figsize=(9, 5))
    plt.title("Feature Importance")
    plt.xlabel("Importance")
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
