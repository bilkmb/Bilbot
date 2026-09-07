# Telegram Trading Alert Bot

Alert-only Telegram scanner for the user's requested visual logic.

## Markets

15 crypto markets:
BTC, ETH, BNB, XRP, SOL, ADA, DOGE, TRX, AVAX, LINK, DOT, LTC, BCH, SUI, TON

Plus:
- XAUUSD (Gold)
- XAGUSD (Silver)

Default timeframe: 1H.

## Signal logic

The engine is intentionally conservative:

1. Gravity Trend Levels produces a B/S switch.
2. The B/S setup remains eligible for the configured expiry window (default 3 closed candles).
3. The band and trendline must be the same required colour:
   - LONG = green/green
   - SHORT = red/red
4. Strategy Builder confirmation filters are checked.
5. Alert is generated from a closed candle, not the still-forming candle.
6. The bot does not place exchange orders.

The supplied Gravity source explicitly defines its buy/sell switch from crossovers of the adaptive upper/lower trail and maintains a persistent trend state used for the cloud colour.

## Telegram commands

- `/start`
- `/help`
- `/watchlist`
- `/status`
- `/entry ADAUSDT long 0.2187`
- `/entry ADAUSDT short 0.2187`
- `/exit ADAUSDT`

The entry command is manual. The bot calculates:
- LONG TP = entry × 1.05
- SHORT TP = entry × 0.95

## Installation

1. Install Python 3.11+.
2. Create a Telegram bot with BotFather and copy its token.
3. Get your private Telegram chat ID.
4. Copy `.env.example` to `.env`.
5. Fill in `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
6. Install packages:

   `pip install -r requirements.txt`

7. Start:

   `python bot.py`

## Important source-fidelity note

The original Strategy Builder supplied with this project is a 4,466-line Pine script containing many optional indicators and their own exact implementations.

This package isolates the Telegram/scanner/entry/TP architecture and implements the visible confirmation set as practical Python equivalents. It does NOT claim mathematical identity with every internal line of the original Pine script.

For a production-grade one-for-one match, the exact active input values and the exact Pine implementations of every enabled confirmation should be ported/tested against TradingView bar-by-bar. Until that validation is done, treat alerts as experimental and verify them on TradingView before acting.

Gold and Silver are obtained through Yahoo Finance's public chart endpoint in the default configuration, so metal quotes can differ from a broker's exact XAUUSD/XAGUSD feed.

## No automatic trading

No exchange API trading keys are requested or used. The bot only sends alerts and tracks manual entries.
