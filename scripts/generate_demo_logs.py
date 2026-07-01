#!/usr/bin/env python3
"""
generate_demo_logs.py

Offline demonstration script.

IMPORTANT: This script does NOT call the real Binance Futures Testnet API.
It exists purely so the full request -> validate -> log -> response pipeline
can be exercised and inspected without live API credentials or network
access (useful for grading environments / CI / sandboxes that can't reach
testnet.binancefuture.com).

Every log line produced by this script is prefixed with [SIMULATED] in the
order summary so it is never confused with a genuine testnet response.

To generate REAL log files against the actual Binance Futures Testnet,
set your credentials and run cli.py directly instead - see README.md,
section "How to run".

Usage:
    python scripts/generate_demo_logs.py
"""

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.client import FuturesTestnetClient
from bot.logging_config import get_logger
from bot.orders import OrderRequest, place_order
from bot.validators import validate_order_request

logger = get_logger()


def _fake_binance_response(order_id: int, symbol: str, side: str, order_type: str,
                            quantity: str, price: str | None) -> dict:
    """Build a response shaped exactly like Binance's real futures_create_order
    payload, so downstream code (orders.py) is exercised identically to how
    it would be against the live testnet."""
    return {
        "orderId": order_id,
        "symbol": symbol,
        "status": "FILLED" if order_type == "MARKET" else "NEW",
        "clientOrderId": f"demo_{order_id}",
        "price": price or "0",
        "avgPrice": price or "65000.10",
        "origQty": quantity,
        "executedQty": quantity if order_type == "MARKET" else "0",
        "cumQty": quantity if order_type == "MARKET" else "0",
        "type": "STOP" if order_type == "STOP_LIMIT" else order_type,
        "side": side,
        "timeInForce": "GTC",
    }


def run_demo_order(symbol, side, order_type, quantity, price=None, stop_price=None, fake_order_id=None):
    logger.info("[SIMULATED] ---- Demo order run (no live network call) ----")

    validated = validate_order_request(symbol, side, order_type, quantity, price, stop_price)
    request = OrderRequest(**validated)

    with patch.object(FuturesTestnetClient, "__init__", return_value=None), \
         patch.object(
             FuturesTestnetClient,
             "place_order",
             return_value=_fake_binance_response(
                 fake_order_id, request.symbol, request.side, request.order_type,
                 str(request.quantity), str(request.price) if request.price else None,
             ),
         ):
        client = FuturesTestnetClient()
        result = place_order(client, request)

    print(f"[SIMULATED] {order_type} order -> success={result.success}, "
          f"orderId={result.order_id}, status={result.status}")
    return result


if __name__ == "__main__":
    print("Generating simulated MARKET and LIMIT order logs -> logs/trading_bot.log")
    print("These are OFFLINE demo runs, not real Binance Testnet orders.\n")

    run_demo_order("btcusdt", "BUY", "market", "0.01", fake_order_id=100001)
    run_demo_order("btcusdt", "SELL", "limit", "0.01", price="65000", fake_order_id=100002)
    run_demo_order("btcusdt", "SELL", "stop_limit", "0.01", price="64000", stop_price="64500", fake_order_id=100003)

    print("\nDone. Inspect logs/trading_bot.log for the full request/response trail.")
