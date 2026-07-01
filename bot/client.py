"""
Thin wrapper around the Binance Futures (USDT-M) Testnet REST API.

Implemented with plain `requests` + HMAC-SHA256 signing rather than the
python-binance package so the signing/auth flow is fully transparent and
there is no dependency on a third-party wrapper being kept up to date
with Binance's API. Swapping this for python-binance is straightforward
if preferred (see README).

This module is the ONLY place that knows about HTTP/Binance specifics.
Everything above it (orders.py, cli.py) talks to plain Python objects.
"""

import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

from bot.config import (
    API_KEY,
    API_SECRET,
    BASE_URL,
    RECV_WINDOW_MS,
    REQUEST_TIMEOUT_SECONDS,
)

logger = logging.getLogger("trading_bot")


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx / error-coded response."""


class BinanceNetworkError(Exception):
    """Raised on connection issues, timeouts, DNS failures, etc."""


class BinanceFuturesClient:
    """
    Minimal signed REST client for Binance Futures Testnet (USDT-M).
    """

    def __init__(self, api_key: str = API_KEY, api_secret: str = API_SECRET,
                 base_url: str = BASE_URL):
        if not api_key or not api_secret:
            raise ValueError(
                "Missing API credentials. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET (env vars or .env file)."
            )
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ---------- internal helpers ----------

    def _sign(self, params: dict) -> dict:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW_MS
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, params: dict = None, signed: bool = False):
        url = f"{self.base_url}{path}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.info("REQUEST %s %s | params=%s", method, path, _redact(params))

        try:
            response = self.session.request(
                method, url, params=params, timeout=REQUEST_TIMEOUT_SECONDS
            )
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR %s %s | %s", method, path, exc)
            raise BinanceNetworkError(f"Network error calling {path}: {exc}") from exc

        logger.info("RESPONSE %s %s | status=%s body=%s",
                     method, path, response.status_code, response.text)

        try:
            data = response.json()
        except ValueError:
            data = {"raw": response.text}

        if response.status_code != 200:
            code = data.get("code") if isinstance(data, dict) else None
            msg = data.get("msg") if isinstance(data, dict) else response.text
            logger.error("API ERROR %s %s | status=%s code=%s msg=%s",
                          method, path, response.status_code, code, msg)
            raise BinanceAPIError(
                f"Binance API error (status={response.status_code}, code={code}): {msg}"
            )

        return data

    # ---------- public endpoints ----------

    def ping(self):
        return self._request("GET", "/fapi/v1/ping")

    def get_exchange_info(self):
        return self._request("GET", "/fapi/v1/exchangeInfo")

    # ---------- signed / trading endpoints ----------

    def get_account(self):
        return self._request("GET", "/fapi/v2/account", signed=True)

    def create_order(self, symbol: str, side: str, order_type: str, quantity: float,
                      price: float = None, stop_price: float = None,
                      time_in_force: str = "GTC"):
        """
        Places an order on Binance Futures Testnet.

        MARKET orders: only symbol/side/type/quantity are sent.
        LIMIT orders: also require price + timeInForce.
        STOP / STOP_MARKET (bonus): require stopPrice (+ price for STOP).
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force
        elif order_type == "STOP":
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = time_in_force
        elif order_type == "STOP_MARKET":
            params["stopPrice"] = stop_price

        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int):
        return self._request(
            "GET", "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )


def _redact(params: dict) -> dict:
    """Never write the signature or API key into log files."""
    redacted = dict(params)
    if "signature" in redacted:
        redacted["signature"] = "***REDACTED***"
    return redacted