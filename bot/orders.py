"""
Order placement logic.

This is the layer between the CLI and the raw API client. It:
  1. validates input,
  2. logs a clear "order request summary",
  3. calls the client,
  4. normalizes/logs the response,
  5. returns a simple result object the CLI can print or a caller can assert on.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.validators import ValidationError, validate_order_params

logger = logging.getLogger("trading_bot")


@dataclass
class OrderResult:
    success: bool
    request: dict
    response: dict = field(default_factory=dict)
    error: Optional[str] = None

    def summary(self) -> str:
        if not self.success:
            return f"FAILED: {self.error}"
        r = self.response
        return (
            f"SUCCESS | orderId={r.get('orderId')} status={r.get('status')} "
            f"executedQty={r.get('executedQty')} avgPrice={r.get('avgPrice')}"
        )


class OrderManager:
    def __init__(self, client: BinanceFuturesClient = None):
        self.client = client or BinanceFuturesClient()

    def place_order(self, symbol, side, order_type, quantity,
                     price=None, stop_price=None, time_in_force="GTC") -> OrderResult:
        # 1. Validate
        try:
            clean = validate_order_params(
                symbol, side, order_type, quantity, price, stop_price
            )
        except ValidationError as exc:
            logger.error("VALIDATION FAILED | %s", exc)
            return OrderResult(success=False, request={}, error=str(exc))

        request_summary = {
            "symbol": clean["symbol"],
            "side": clean["side"],
            "type": clean["order_type"],
            "quantity": clean["quantity"],
            "price": clean["price"],
            "stopPrice": clean["stop_price"],
        }
        logger.info("ORDER REQUEST SUMMARY | %s", request_summary)

        # 2. Call API
        try:
            response = self.client.create_order(
                symbol=clean["symbol"],
                side=clean["side"],
                order_type=clean["order_type"],
                quantity=clean["quantity"],
                price=clean["price"],
                stop_price=clean["stop_price"],
                time_in_force=time_in_force,
            )
        except BinanceAPIError as exc:
            logger.error("ORDER FAILED (API ERROR) | request=%s | error=%s",
                          request_summary, exc)
            return OrderResult(success=False, request=request_summary, error=str(exc))
        except BinanceNetworkError as exc:
            logger.error("ORDER FAILED (NETWORK ERROR) | request=%s | error=%s",
                          request_summary, exc)
            return OrderResult(success=False, request=request_summary, error=str(exc))
        except Exception as exc:  # last-resort guard so the CLI never crashes raw
            logger.exception("ORDER FAILED (UNEXPECTED ERROR) | request=%s", request_summary)
            return OrderResult(success=False, request=request_summary, error=str(exc))

        logger.info("ORDER SUCCEEDED | request=%s | response=%s", request_summary, response)
        return OrderResult(success=True, request=request_summary, response=response)