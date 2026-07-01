"""
Configuration and constants for the trading bot.

API credentials are loaded from environment variables so that secrets
never get hard-coded or committed to source control:

    BINANCE_API_KEY
    BINANCE_API_SECRET

You can export them in your shell, or put them in a `.env` file in the
project root (a `.env.example` is provided) and load it with
`python-dotenv` (already wired up below).
"""

import os

try:
    # Optional convenience: auto-load a .env file if python-dotenv is installed.
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- Binance Futures Testnet ---
BASE_URL = "https://testnet.binancefuture.com"

API_KEY = os.getenv("BINANCE_API_KEY", "")
API_SECRET = os.getenv("BINANCE_API_SECRET", "")

# Networking
REQUEST_TIMEOUT_SECONDS = 10
RECV_WINDOW_MS = 5000

# Logging
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP", "STOP_MARKET"}
VALID_TIME_IN_FORCE = {"GTC", "IOC", "FOK"}