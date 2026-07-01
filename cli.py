#!/usr/bin/env python3
"""
CLI entry point for the Simplified Trading Bot (Binance Futures Testnet).

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

Stop-market order (bonus order type):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000
"""

import argparse
import sys

from bot.logging_config import setup_logger
from bot.orders import OrderManager

logger = setup_logger()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET / LIMIT (and bonus STOP_MARKET) orders on "
                    "Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"],
                         help="Order side")
    parser.add_argument("--type", required=True, dest="order_type",
                         choices=["MARKET", "LIMIT", "STOP", "STOP_MARKET",
                                  "market", "limit", "stop", "stop_market"],
                         help="Order type")
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument("--price", type=float, default=None,
                         help="Limit price (required for LIMIT / STOP orders)")
    parser.add_argument("--stop-price", type=float, default=None,
                         help="Stop trigger price (required for STOP / STOP_MARKET orders)")
    parser.add_argument("--time-in-force", default="GTC", choices=["GTC", "IOC", "FOK"],
                         help="Time in force for LIMIT/STOP orders (default: GTC)")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    print("=" * 60)
    print("ORDER REQUEST")
    print("=" * 60)
    print(f"  Symbol      : {args.symbol}")
    print(f"  Side        : {args.side}")
    print(f"  Type        : {args.order_type}")
    print(f"  Quantity    : {args.quantity}")
    print(f"  Price       : {args.price if args.price is not None else '-'}")
    print(f"  Stop Price  : {args.stop_price if args.stop_price is not None else '-'}")
    print("=" * 60)

    try:
        manager = OrderManager()
    except ValueError as exc:
        # Missing API credentials, etc.
        print(f"\n[CONFIG ERROR] {exc}")
        logger.error("CONFIG ERROR | %s", exc)
        return 1

    result = manager.place_order(
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
        time_in_force=args.time_in_force,
    )

    print("\nORDER RESPONSE")
    print("=" * 60)
    if result.success:
        r = result.response
        print(f"  Status       : SUCCESS")
        print(f"  Order ID     : {r.get('orderId')}")
        print(f"  Order Status : {r.get('status')}")
        print(f"  Executed Qty : {r.get('executedQty')}")
        print(f"  Avg Price    : {r.get('avgPrice')}")
        print("=" * 60)
        return 0
    else:
        print(f"  Status       : FAILED")
        print(f"  Reason       : {result.error}")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())