import time
import requests
import pandas as pd
import yfinance as yf

_cache = {}
TTL = 60  # ثانية

YF_MAP = {  # فريم -> (interval, period, resample)
    "15m": ("15m", "60d", None),
    "1h": ("60m", "730d", None),
    "4h": ("60m", "730d", "4h"),
    "1d": ("1d", "5y", None),
    "1w": ("1wk", "10y", None),
}
BINANCE_HOSTS = ["https://api.binance.com", "https://data-api.binance.vision"]


def _from_df(df):
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    t = [int(x.timestamp()) for x in df.index]
    return t, df["Open"].tolist(), df["High"].tolist(), df["Low"].tolist(), df["Close"].tolist()


def fetch_yahoo(symbol, tf):
    interval, period, resample = YF_MAP[tf]
    df = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=False)
    if df is None or df.empty:
        raise ValueError("لا توجد بيانات لهذا الرمز")
    if resample:
        df = df.resample(resample, origin="start_day").agg(
            {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    return _from_df(df)


def fetch_binance(symbol, tf):
    last_err = None
    for host in BINANCE_HOSTS:
        try:
            r = requests.get(f"{host}/api/v3/klines",
                             params={"symbol": symbol.upper(), "interval": tf, "limit": 1000}, timeout=10)
            r.raise_for_status()
            k = r.json()
            if not k:
                raise ValueError("لا توجد بيانات لهذا الرمز")
            return ([int(x[0]) // 1000 for x in k], [float(x[1]) for x in k], [float(x[2]) for x in k],
                    [float(x[3]) for x in k], [float(x[4]) for x in k])
        except Exception as e:  # جرّب المضيف التالي
            last_err = e
    raise last_err


def get_candles(market, symbol, tf):
    key = (market, symbol, tf)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < TTL:
        return hit[1]
    data = fetch_binance(symbol, tf) if market == "crypto" else fetch_yahoo(symbol, tf)
    _cache[key] = (time.time(), data)
    return data
