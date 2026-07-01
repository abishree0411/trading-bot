#!/usr/bin/env python3
"""
cli.py

Command-line entry point for the Binance Futures Testnet trading bot.

Examples:
    # Market order
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    # Limit order
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

    # Stop-Limit order (bonus order type)
    python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \\
        --quantity 0.01 --price 64000 --stop-price 64500

Exit codes:
    0 - order placed successfully
    1 - input validation error
    2 - client/API/network error
"""

import argparse
import sys

from bot.client import BinanceClientError, FuturesTestnetClient
from bot.logging_config import setup_logger
from bot.orders import OrderRequest, place_order, summarize_request
from bot.validators import ValidationError, validate_order_request

logger = setup_logger()


def build_arg_parser() -> argparse.ArgumentParser:
    """Construct the argparse CLI parser."""
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place Market / Limit / Stop-Limit orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", required=False, default=None, help="Required for LIMIT / STOP_LIMIT orders")
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        required=False,
        default=None,
        help="Required for STOP_LIMIT orders (trigger price)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and print the order summary without sending it to Binance",
    )
    return parser


def main(argv=None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    # ---- 1. Validate input ----------------------------------------------
    try:
        validated = validate_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"[INVALID INPUT] {exc}")
        return 1

    request = OrderRequest(**validated)

    print("Order request summary:")
    print(f"  {summarize_request(request)}")

    if args.dry_run:
        print("[DRY RUN] Order was validated but not sent (--dry-run set).")
        return 0

    # ---- 2. Initialize client --------------------------------------------
    try:
        client = FuturesTestnetClient()
        client.ping()
    except BinanceClientError as exc:
        logger.error("Could not initialize Binance client: %s", exc)
        print(f"[CONNECTION ERROR] {exc}")
        return 2

    # ---- 3. Place order ----------------------------------------------------
    result = place_order(client, request)

    if result.success:
        print("\nOrder response:")
        print(f"  orderId       : {result.order_id}")
        print(f"  status        : {result.status}")
        print(f"  executedQty   : {result.executed_qty}")
        print(f"  avgPrice      : {result.avg_price}")
        print("\n[SUCCESS] Order placed on Binance Futures Testnet.")
        return 0
    else:
        print(f"\n[FAILED] Order was not placed: {result.error_message}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
