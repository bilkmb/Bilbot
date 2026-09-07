import asyncio
import logging
import time
from config import SETTINGS
from storage import StateStore
from scanner import MarketScanner
from strategy import evaluate
from telegram_bot import TelegramBot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

class Engine:
    def __init__(self):
        self.settings = SETTINGS
        self.store = StateStore()
        self.scanner = MarketScanner(self.settings)
        self.tg = TelegramBot(self.settings, self.store)
        self.loop = None

    async def scan_loop(self):
        while True:
            try:
                results = await self.scanner.scan_all(lambda df: evaluate(df, self.settings))
                await self.process_signals(results)
                await self.process_tp(results)
            except Exception:
                logging.exception("Scan cycle failed")
            await asyncio.sleep(self.settings.scan_seconds)

    async def process_signals(self, results):
        for symbol, r in results.items():
            if r.get("signal") not in ("LONG","SHORT"):
                continue
            key = f"{symbol}:{r['signal']}"
            if not self.store.can_alert(key, r["candle_time"]):
                continue
            conf = r.get("confirmations", {})
            passed = sum(v == (1 if r["signal"]=="LONG" else -1) for v in conf.values())
            await self.tg.send(
                f"{'🟢' if r['signal']=='LONG' else '🔴'} {r['signal']} SIGNAL\n"
                f"Symbol: {symbol}\nTimeframe: {self.settings.timeframe}\n"
                f"Price: {r['price']:.8g}\n"
                f"B/S confirmed: {r['bars_since_bs']} candle(s) ago\n"
                f"Band: {r['band_color'].upper()}\n"
                f"Trendline: {r['trendline_color'].upper()}\n"
                f"Confirmations: {passed}/{len(conf)}\n"
                f"TP target: {'+5%' if r['signal']=='LONG' else '-5%'}\n"
                f"MANUAL ENTRY ONLY"
            )

    async def process_tp(self, results):
        entries = self.store.entries()
        for symbol, e in entries.items():
            r = results.get(symbol)
            if not r or "price" not in r:
                continue
            # Scanner result price is the latest closed candle.
            price = r["price"]
            entry = float(e["price"])
            side = e["side"]
            hit = price >= entry*1.05 if side=="long" else price <= entry*0.95
            if hit:
                key = f"TP:{symbol}:{side}:{entry}"
                if self.store.can_alert(key, str(r.get("candle_time", ""))):
                    await self.tg.send(
                        f"🎯 {symbol} {side.upper()} TP +5% REACHED\n"
                        f"Entry: {entry:.8g}\nCurrent/closed price: {price:.8g}\n"
                        f"MANUAL EXIT NOW\n"
                        f"Tracking remains active until /exit {symbol}"
                    )

    def run(self):
        # Run Telegram polling in its own thread/event loop and scanner in the same
        # process using the Telegram application's bot object.
        import threading
        def tg_thread():
            self.tg.run()
        t = threading.Thread(target=tg_thread, daemon=True)
        t.start()
        asyncio.run(self.scan_loop())

if __name__ == "__main__":
    if not SETTINGS.telegram_token:
        raise SystemExit("Missing TELEGRAM_BOT_TOKEN. Copy .env.example to .env and fill it.")
    if not SETTINGS.allowed_chat_id:
        raise SystemExit("Missing TELEGRAM_CHAT_ID. Copy .env.example to .env and fill it.")
    Engine().run()
