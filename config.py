import os
from dataclasses import dataclass

CRYPTO_SYMBOLS = [
    "BTCUSDT","ETHUSDT","BNBUSDT","XRPUSDT","SOLUSDT",
    "ADAUSDT","DOGEUSDT","TRXUSDT","AVAXUSDT","LINKUSDT",
    "DOTUSDT","LTCUSDT","BCHUSDT","SUIUSDT","TONUSDT",
]

# Metals use Yahoo Finance by default:
# XAUUSD=X = Gold, XAGUSD=X = Silver.
METAL_SYMBOLS = {"XAUUSD": "XAUUSD=X", "XAGUSD": "XAGUSD=X"}

@dataclass
class Settings:
    timeframe: str = os.getenv("TIMEFRAME", "1h")
    scan_seconds: int = int(os.getenv("SCAN_SECONDS", "60"))
    signal_expiry: int = int(os.getenv("SIGNAL_EXPIRY", "3"))
    take_profit_pct: float = float(os.getenv("TAKE_PROFIT_PCT", "5"))
    color_match_required: bool = os.getenv("COLOR_MATCH_REQUIRED", "true").lower() == "true"
    min_confirmations: int = int(os.getenv("MIN_CONFIRMATIONS", "13"))
    telegram_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    allowed_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")
    timezone: str = os.getenv("TIMEZONE", "Asia/Muscat")

    # Data providers
    binance_base_url: str = os.getenv("BINANCE_BASE_URL", "https://api.binance.com")
    metals_enabled: bool = os.getenv("METALS_ENABLED", "true").lower() == "true"

    # Gravity Trend Levels source inputs from the supplied Pine source.
    gravity_trend_length: int = int(os.getenv("GRAVITY_TREND_LENGTH", "14"))
    gravity_lookback: int = int(os.getenv("GRAVITY_LOOKBACK", "19"))
    gravity_decay: float = float(os.getenv("GRAVITY_DECAY", "0.96"))
    gravity_mad_length: int = int(os.getenv("GRAVITY_MAD_LENGTH", "24"))
    gravity_trail_min: float = float(os.getenv("GRAVITY_TRAIL_MIN", "1.0"))
    gravity_trail_max: float = float(os.getenv("GRAVITY_TRAIL_MAX", "1.0"))

SETTINGS = Settings()

# The screenshot showed these Strategy Builder rows:
# RQK, SuperTrend, Trendline Breakout, Range Detector, Heiken-Ashi Oscillator,
# Donchian Trend Ribbon, TSI, TDFI, Ichimoku, SSL, RSI MA Cross, Chaikin Money Flow, Volume.
#
# Keep the list configurable because the screenshot shows the current dashboard state,
# while the original Pine script has many optional confirmation switches.
SCREENSHOT_CONFIRMATIONS = [
    "rqk", "supertrend", "trendline_breakout", "range_detector",
    "ha_oscillator", "donchian", "tsi", "tdfi", "ichimoku",
    "ssl", "rsi_ma", "cmf", "volume"
]
