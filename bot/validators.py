"""
Input validation for order parameters.

Kept separate from the CLI and API layers so validation rules can be
unit-tested in isolation and reused by any future interface (e.g. a
future web UI) without duplicating logic.
"""

from bot.config import VALID_ORDER_TYPES, VALID_SIDES


class ValidationError(Exception):
    """Raised when user-supplied order parameters fail validation."""


def validate_symbol(symbol: str) -> str:
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol must not be empty.")
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValidationError(f"Symbol '{symbol}' looks invalid (expected e.g. BTCUSDT).")
    return symbol


def validate_side(side: str) -> str:
    side = (side or "").strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = (order_type or "").strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be numeric, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return quantity


def validate_price(price, order_type: str):
    """Price is required for LIMIT/STOP orders and must be > 0 if given."""
    if order_type in ("LIMIT", "STOP") and price is None:
        raise ValidationError(f"Price is required for {order_type} orders.")
    if price is not None:
        try:
            price = float(price)
        except (TypeError, ValueError):
            raise ValidationError(f"Price must be numeric, got '{price}'.")
        if price <= 0:
            raise ValidationError("Price must be greater than 0.")
    return price


def validate_stop_price(stop_price, order_type: str):
    if order_type in ("STOP", "STOP_MARKET") and stop_price is None:
        raise ValidationError(f"Stop price is required for {order_type} orders.")
    if stop_price is not None:
        try:
            stop_price = float(stop_price)
        except (TypeError, ValueError):
            raise ValidationError(f"Stop price must be numeric, got '{stop_price}'.")
        if stop_price <= 0:
            raise ValidationError("Stop price must be greater than 0.")
    return stop_price


def validate_order_params(symbol, side, order_type, quantity, price=None, stop_price=None):
    """
    Run all validations and return a clean, normalized dict of params.
    Raises ValidationError on the first failure with a clear message.
    """
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_side(side)
    clean_type = validate_order_type(order_type)
    clean_qty = validate_quantity(quantity)
    clean_price = validate_price(price, clean_type)
    clean_stop_price = validate_stop_price(stop_price, clean_type)

    return {
        "symbol": clean_symbol,
        "side": clean_side,
        "order_type": clean_type,
        "quantity": clean_qty,
        "price": clean_price,
        "stop_price": clean_stop_price,
    }