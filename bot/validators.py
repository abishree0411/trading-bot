"""
validators.py

Pure input-validation helpers for the trading bot CLI.

Kept deliberately dependency-free (no Binance client, no logging side
effects) so it can be unit tested in isolation and reused by both the
CLI layer and, if needed, a future GUI/API layer.

All validators raise ValidationError on bad input, which the CLI layer
catches and reports cleanly to the user.
"""

import re
from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}

# Loose symbol check: 5-20 uppercase letters/digits, e.g. BTCUSDT, ETHUSDT
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,20}$")


class ValidationError(Exception):
    """Raised when user-supplied CLI input fails validation."""


def validate_symbol(symbol: str) -> str:
    """
    Normalize and validate a trading pair symbol.

    Args:
        symbol: raw symbol string, e.g. "btcusdt"

    Returns:
        Uppercased, validated symbol string, e.g. "BTCUSDT"

    Raises:
        ValidationError: if the symbol is empty or doesn't match the
            expected alphanumeric pattern Binance uses for USDT-M pairs.
    """
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol cannot be empty.")

    normalized = symbol.strip().upper()
    if not _SYMBOL_RE.match(normalized):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected an alphanumeric pair like 'BTCUSDT'."
        )
    return normalized


def validate_side(side: str) -> str:
    """
    Validate order side.

    Args:
        side: raw side string, e.g. "buy"

    Returns:
        "BUY" or "SELL"

    Raises:
        ValidationError: if side is not BUY or SELL.
    """
    normalized = (side or "").strip().upper()
    if normalized not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be one of {sorted(VALID_SIDES)}.")
    return normalized


def validate_order_type(order_type: str) -> str:
    """
    Validate order type.

    Args:
        order_type: raw order type string, e.g. "market"

    Returns:
        "MARKET", "LIMIT", or "STOP_LIMIT"

    Raises:
        ValidationError: if the type is not supported.
    """
    normalized = (order_type or "").strip().upper()
    if normalized not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of {sorted(VALID_ORDER_TYPES)}."
        )
    return normalized


def validate_quantity(quantity) -> Decimal:
    """
    Validate order quantity.

    Args:
        quantity: raw quantity, string or number.

    Returns:
        A positive Decimal.

    Raises:
        ValidationError: if quantity is not a positive number.
    """
    try:
        value = Decimal(str(quantity))
    except (InvalidOperation, TypeError):
        raise ValidationError(f"Quantity '{quantity}' is not a valid number.")

    if value <= 0:
        raise ValidationError("Quantity must be greater than zero.")
    return value


def validate_price(price, required: bool) -> Decimal | None:
    """
    Validate order price. Required for LIMIT / STOP_LIMIT orders, ignored
    (and expected to be None) for MARKET orders.

    Args:
        price: raw price, string/number/None.
        required: whether price is mandatory for the chosen order type.

    Returns:
        A positive Decimal, or None if price is not required and not supplied.

    Raises:
        ValidationError: if required but missing/invalid, or if supplied
            but not a positive number.
    """
    if price is None or str(price).strip() == "":
        if required:
            raise ValidationError("Price is required for LIMIT / STOP_LIMIT orders.")
        return None

    try:
        value = Decimal(str(price))
    except (InvalidOperation, TypeError):
        raise ValidationError(f"Price '{price}' is not a valid number.")

    if value <= 0:
        raise ValidationError("Price must be greater than zero.")
    return value


def validate_stop_price(stop_price, required: bool) -> Decimal | None:
    """
    Validate stop price, required only for STOP_LIMIT orders.

    Args:
        stop_price: raw stop price, string/number/None.
        required: whether this field is mandatory (True for STOP_LIMIT).

    Returns:
        A positive Decimal, or None if not required and not supplied.

    Raises:
        ValidationError: if required but missing/invalid, or supplied but
            not a positive number.
    """
    if stop_price is None or str(stop_price).strip() == "":
        if required:
            raise ValidationError("Stop price is required for STOP_LIMIT orders.")
        return None

    try:
        value = Decimal(str(stop_price))
    except (InvalidOperation, TypeError):
        raise ValidationError(f"Stop price '{stop_price}' is not a valid number.")

    if value <= 0:
        raise ValidationError("Stop price must be greater than zero.")
    return value


def validate_order_request(symbol, side, order_type, quantity, price=None, stop_price=None) -> dict:
    """
    Run full validation on a complete order request and return a
    normalized dict ready for the orders layer.

    Raises:
        ValidationError: on the first invalid field encountered.
    """
    normalized_type = validate_order_type(order_type)
    price_required = normalized_type in ("LIMIT", "STOP_LIMIT")
    stop_required = normalized_type == "STOP_LIMIT"

    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": normalized_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, required=price_required),
        "stop_price": validate_stop_price(stop_price, required=stop_required),
    }
