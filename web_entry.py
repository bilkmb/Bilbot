import asyncio
import logging
import os
from aiohttp import web
from bot import Engine, SETTINGS

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

async def health(request):
    return web.json_response({"status": "ok", "service": "telegram-trading-alert-bot"})

async def start_web():
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logging.info("Health server listening on port %s", port)
    return runner

async def main():
    if not SETTINGS.telegram_token:
        raise SystemExit("Missing TELEGRAM_BOT_TOKEN")
    if not SETTINGS.allowed_chat_id:
        raise SystemExit("Missing TELEGRAM_CHAT_ID")

    engine = Engine()

    import threading
    t = threading.Thread(target=engine.tg.run, daemon=True)
    t.start()

    runner = await start_web()
    try:
        await engine.scan_loop()
    finally:
        await runner.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
