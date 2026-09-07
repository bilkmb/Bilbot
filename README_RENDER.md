# Render deployment

This version exposes `/health` on Render's `PORT` while running the Telegram polling bot and scanner.

Environment variables required:
- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID

The bot is alert-only. It does not place exchange orders.

Important: Render's Free Web Service can spin down when idle, so this is suitable for testing but should not be treated as guaranteed 24/7 operation on the free tier.
