import os
import requests
import yfinance as yf
import pandas as pd

# Complete Nifty 50 + Sensex 30 stocks list (50 unique NSE symbols)
STOCKS = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BEL.NS", "BHARTIARTL.NS",
    "BSE.NS", "CIPLA.NS", "COALINDIA.NS", "DRREDDY.NS", "EICHERMOT.NS",
    "ETERNAL.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS",
    "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "INDIGO.NS", "INFY.NS",
    "ITC.NS", "JIOFIN.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS",
    "M&M.NS", "MARUTI.NS", "MAXHEALTH.NS", "NESTLEIND.NS", "NTPC.NS",
    "ONGC.NS", "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SBIN.NS",
    "SHRIRAMFIN.NS", "SUNPHARMA.NS", "TATACONSUM.NS", "TATASTEEL.NS", "TCS.NS",
    "TECHM.NS", "TITAN.NS", "TMPV.NS", "TRENT.NS", "ULTRACEMCO.NS"
]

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

# Download all 50 stocks in one fast batch
data = yf.download(STOCKS, period="60d", interval="5m", group_by="ticker", threads=True, progress=False)

alerts = []

for ticker in STOCKS:
    try:
        df = data[ticker]
        close = df["Close"].squeeze().dropna()
        if len(close) < 205:
            continue

        ema200 = close.ewm(span=200, adjust=False).mean()
        rsi = calc_rsi(close, 14)

        # Last closed 5m candle (-2) vs previous candle (-3)
        curr_close, curr_ema = float(close.iloc[-2]), float(ema200.iloc[-2])
        curr_rsi, prev_rsi = float(rsi.iloc[-2]), float(rsi.iloc[-3])
        name = ticker.replace(".NS", "")

        # 1. Oversold in Uptrend: Close > 200 EMA & RSI crossed below 30
        if curr_close > curr_ema and prev_rsi >= 30 and curr_rsi < 30:
            alerts.append(f"🟢 *{name}* | OVERSOLD\nPrice: {curr_close:.2f} (> EMA: {curr_ema:.2f}) | RSI: {curr_rsi:.1f}")

        # 2. Overbought in Downtrend: Close < 200 EMA & RSI crossed above 80
        elif curr_close < curr_ema and prev_rsi <= 80 and curr_rsi > 80:
            alerts.append(f"🔴 *{name}* | OVERBOUGHT\nPrice: {curr_close:.2f} (< EMA: {curr_ema:.2f}) | RSI: {curr_rsi:.1f}")
    except Exception:
        continue

if alerts:
    send_telegram("📊 *5m Nifty 50 & Sensex Stock Alerts*\n\n" + "\n\n".join(alerts))
      
