import os
import requests
import yfinance as yf
import pandas as pd

# NSE Indices to monitor (Yahoo Finance symbols)
INDICES = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK",
    "FIN NIFTY": "^CNXFIN",
    "NIFTY IT": "^CNXIT",
    "SENSEX": "^BSESN"
}

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"})

def calc_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

for name, ticker in INDICES.items():
    df = yf.download(ticker, period="60d", interval="15m", progress=False)
    if df.empty or len(df) < 205:
        continue

    close = df["Close"].squeeze()
    ema200 = close.ewm(span=200, adjust=False).mean()
    rsi = calc_rsi(close, 14)

    # Check the last CLOSED 15m candle (-2) vs the one before it (-3)
    curr_close, curr_ema = float(close.iloc[-2]), float(ema200.iloc[-2])
    curr_rsi, prev_rsi = float(rsi.iloc[-2]), float(rsi.iloc[-3])

    # 1. Oversold in Uptrend: Close > 200 EMA & RSI crossed below 30
    if curr_close > curr_ema and prev_rsi >= 30 and curr_rsi < 30:
        send_telegram(f"🟢 *OVERSOLD (UPTREND)*\n*{name}* (15m)\nPrice: {curr_close:.2f} (> 200 EMA: {curr_ema:.2f})\nRSI(14): {curr_rsi:.2f}")

    # 2. Overbought in Downtrend: Close < 200 EMA & RSI crossed above 80
    elif curr_close < curr_ema and prev_rsi <= 80 and curr_rsi > 80:
        send_telegram(f"🔴 *OVERBOUGHT (DOWNTREND)*\n*{name}* (15m)\nPrice: {curr_close:.2f} (< 200 EMA: {curr_ema:.2f})\nRSI(14): {curr_rsi:.2f}")
