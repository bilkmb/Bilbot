import asyncio
import time
import aiohttp
import pandas as pd
from datetime import datetime, timezone
from config import CRYPTO_SYMBOLS, METAL_SYMBOLS

BINANCE_INTERVAL = {"1h": "1h", "4h": "4h", "15m": "15m", "5m": "5m"}

class MarketScanner:
    def __init__(self, settings):
        self.settings = settings

    async def binance_klines(self, session, symbol, limit=300):
        url = f"{self.settings.binance_base_url}/api/v3/klines"
        params = {"symbol": symbol, "interval": BINANCE_INTERVAL[self.settings.timeframe], "limit": limit}
        async with session.get(url, params=params, timeout=15) as r:
            r.raise_for_status()
            rows = await r.json()
        cols = ["open_time","open","high","low","close","volume","close_time","qav","trades","tbav","tqav","ignore"]
        df = pd.DataFrame(rows, columns=cols)
        for c in ["open","high","low","close","volume"]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df["time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
        df = df.set_index("time")
        return df[["open","high","low","close","volume"]]

    async def yahoo_history(self, session, ticker, limit=300):
        # Yahoo chart endpoint; suitable as a no-key fallback for XAUUSD/XAGUSD.
        period2 = int(time.time())
        period1 = period2 - 60*60*24*30
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
        params = {"period1": period1, "period2": period2, "interval": self.settings.timeframe}
        async with session.get(url, params=params, timeout=20) as r:
            r.raise_for_status()
            data = await r.json()
        result = data["chart"]["result"][0]
        q = result["indicators"]["quote"][0]
        idx = pd.to_datetime(result["timestamp"], unit="s", utc=True)
        df = pd.DataFrame({
            "open": q["open"], "high": q["high"], "low": q["low"],
            "close": q["close"], "volume": q.get("volume", [0]*len(idx))
        }, index=idx).dropna()
        return df

    async def fetch(self, symbol):
        async with aiohttp.ClientSession() as session:
            if symbol in METAL_SYMBOLS:
                return await self.yahoo_history(session, METAL_SYMBOLS[symbol])
            return await self.binance_klines(session, symbol)

    def symbols(self):
        s = list(CRYPTO_SYMBOLS)
        if self.settings.metals_enabled:
            s += list(METAL_SYMBOLS.keys())
        return s

    async def scan_all(self, evaluator):
        results = []
        async with aiohttp.ClientSession() as session:
            async def one(symbol):
                try:
                    if symbol in METAL_SYMBOLS:
                        df = await self.yahoo_history(session, METAL_SYMBOLS[symbol])
                    else:
                        df = await self.binance_klines(session, symbol)
                    return symbol, evaluator(df)
                except Exception as e:
                    return symbol, {"signal": None, "error": str(e)}
            results = await asyncio.gather(*(one(s) for s in self.symbols()))
        return dict(results)
