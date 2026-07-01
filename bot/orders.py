"""
orders.py

Order-placement business logic. Translates a validated, normalized
order request (see validators.validate_order_request) into the exact
parameters python-binance's futures_create_order expects, and shapes
the response into a clean summary for the CLI to print.

This module intentionally knows nothing about argparse or stdout
formatting beyond building a plain dict - keeping it reusable if a
different front end (GUI, web API) is added later.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from bot.client import BinanceClientError, FuturesTestnetClient
from bot.logging_config import get_logger

logger = get_logger()


@dataclass
class OrderRequest:
    """Normalized, validated representation of a user's order intent."""

    symbol: str
    side: str  # BUY / SELL
    order_type: str  # MARKET / LIMIT / STOP_LIMIT
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None


@dataclass
class OrderResult:
    """Outcome of an order placement attempt, ready for CLI display.

    Binance uses two different response shapes depending on order type:
      - Regular orders (MARKET/LIMIT): orderId, status, executedQty, avgPrice
      - STOP orders (routed through Binance's Algo Service): algoId,
        algoStatus, triggerPrice - no executedQty/avgPrice since a
        conditional order hasn't executed yet, only been accepted.
    order_id/status below are normalized across both shapes so the CLI
    only needs one code path.
    """

    success: bool
    request: OrderRequest
    order_id: Optional[int] = None
    status: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    raw_response: dict = field(default_factory=dict)
    error_message: Optional[str] = None


def _build_binance_params(request: OrderRequest) -> dict:
    """
    Map a validated OrderRequest onto the exact kwargs Binance's Futures
    order endpoint expects.

    MARKET orders: symbol, side, type, quantity
    LIMIT orders: adds price + timeInForce (GTC - Good Till Cancelled)
    STOP_LIMIT orders: adds stopPrice, uses Binance's STOP order type
    """
    params = {
        "symbol": request.symbol,
        "side": request.side,
        "quantity": str(request.quantity),
    }

    if request.order_type == "MARKET":
        params["type"] = "MARKET"

    elif request.order_type == "LIMIT":
        params["type"] = "LIMIT"
        params["price"] = str(request.price)
        params["timeInForce"] = "GTC"

    elif request.order_type == "STOP_LIMIT":
        # Binance Futures uses "STOP" as the order type for a stop-limit order
        params["type"] = "STOP"
        params["price"] = str(request.price)
        params["stopPrice"] = str(request.stop_price)
        params["timeInForce"] = "GTC"

    else:
        raise ValueError(f"Unsupported order type: {request.order_type}")

    return params


def summarize_request(request: OrderRequest) -> str:
    """Human-readable one-line summary of an order request, printed
    before submission so the user can confirm what's about to happen."""
    parts = [
        f"symbol={request.symbol}",
        f"side={request.side}",
        f"type={request.order_type}",
        f"quantity={request.quantity}",
    ]
    if request.price is not None:
        parts.append(f"price={request.price}")
    if request.stop_price is not None:
        parts.append(f"stopPrice={request.stop_price}")
    return " | ".join(parts)


def _normalize_response(response: dict) -> dict:
    """
    Normalize Binance's two order response shapes into one consistent set
    of fields, so downstream code doesn't need to know which shape it got.

    Regular orders (MARKET/LIMIT) return: orderId, status, executedQty, avgPrice
    Algo/conditional orders (STOP) return: algoId, algoStatus, triggerPrice
      - and have no executedQty/avgPrice, since accepting a conditional
        order isn't the same as it having filled yet.
    """
    if "algoId" in response:
        return {
            "order_id": response.get("algoId"),
            "status": response.get("algoStatus"),
            "executed_qty": None,  # conditional orders haven't executed - only been accepted
            "avg_price": None,
        }
    return {
        "order_id": response.get("orderId"),
        "status": response.get("status"),
        "executed_qty": response.get("executedQty"),
        "avg_price": response.get("avgPrice"),
    }


def place_order(client: FuturesTestnetClient, request: OrderRequest) -> OrderResult:
    """
    Place an order on Binance Futures Testnet and return a normalized result.

    This function never raises for expected failure modes (bad credentials,
    API rejection, network errors) - it catches BinanceClientError and
    returns an OrderResult(success=False, error_message=...) instead, so
    the CLI layer has one consistent shape to handle regardless of outcome.

    Args:
        client: an initialized FuturesTestnetClient.
        request: a validated OrderRequest.

    Returns:
        OrderResult describing success/failure and order details.
    """
    logger.info("Placing order: %s", summarize_request(request))
    params = _build_binance_params(request)

    try:
        response = client.place_order(**params)
    except BinanceClientError as exc:
        logger.error("Order placement failed for %s: %s", summarize_request(request), exc)
        return OrderResult(success=False, request=request, error_message=str(exc))

    normalized = _normalize_response(response)
    result = OrderResult(
        success=True,
        request=request,
        order_id=normalized["order_id"],
        status=normalized["status"],
        executed_qty=normalized["executed_qty"],
        avg_price=normalized["avg_price"],
        raw_response=response,
    )
    logger.info(
        "Order placed successfully: orderId=%s status=%s", result.order_id, result.status
    )
    return result
