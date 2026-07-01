"""
client.py

Thin wrapper around python-binance's Futures client, scoped to the
Binance Futures Testnet (USDT-M). This is the ONLY module that talks
to the network - everything else (orders.py, cli.py) depends on this
abstraction rather than on python-binance directly, so the underlying
HTTP library could be swapped out later without touching business logic.

Every outbound request and inbound response/error is logged here, since
this is the single choke point through which all API traffic flows.
"""

import os
from typing import Any

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException, BinanceRequestException

from bot.logging_config import get_logger

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"

logger = get_logger()


class BinanceClientError(Exception):
    """Raised for any client-layer failure: bad credentials, network issues,
    or an error response from Binance. Wraps the underlying exception so
    callers only need to catch one type."""


class FuturesTestnetClient:
    """
    Wraps binance.client.Client, pinned to the Futures (USDT-M) Testnet.

    Credentials are read from environment variables so they never need
    to be hard-coded or passed on the command line:
        BINANCE_TESTNET_API_KEY
        BINANCE_TESTNET_API_SECRET
    """

    def __init__(self, api_key: str | None = None, api_secret: str | None = None):
        self.api_key = api_key or os.getenv("BINANCE_TESTNET_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_TESTNET_API_SECRET")

        if not self.api_key or not self.api_secret:
            raise BinanceClientError(
                "Missing API credentials. Set BINANCE_TESTNET_API_KEY and "
                "BINANCE_TESTNET_API_SECRET as environment variables (see README)."
            )

        # python-binance exposes a dedicated testnet toggle; we also pin
        # FUTURES_URL explicitly so the intent is unambiguous and future
        # library defaults can't silently change where orders go.
        self._client = Client(self.api_key, self.api_secret, testnet=True)
        self._client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"

        logger.debug("FuturesTestnetClient initialized against %s", FUTURES_TESTNET_BASE_URL)

    def ping(self) -> bool:
        """Basic connectivity/auth check. Returns True if the testnet is reachable."""
        try:
            logger.debug("REQUEST -> futures_ping()")
            self._client.futures_ping()
            logger.info("Connectivity check OK: Binance Futures Testnet reachable.")
            return True
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("Connectivity check failed: %s", exc)
            raise BinanceClientError(f"Could not reach Binance Futures Testnet: {exc}") from exc

    def get_symbol_price(self, symbol: str) -> float:
        """Fetch the current mark price for a symbol (used for order summaries)."""
        try:
            logger.debug("REQUEST -> futures_symbol_ticker(symbol=%s)", symbol)
            ticker = self._client.futures_symbol_ticker(symbol=symbol)
            logger.debug("RESPONSE <- %s", ticker)
            return float(ticker["price"])
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("Failed to fetch price for %s: %s", symbol, exc)
            raise BinanceClientError(f"Failed to fetch price for {symbol}: {exc}") from exc

    def place_order(self, **params: Any) -> dict:
        """
        Submit an order to Binance Futures Testnet.

        Args:
            **params: kwargs passed straight through to
                python-binance's futures_create_order (symbol, side,
                type, quantity, price, timeInForce, stopPrice, etc).

        Returns:
            The raw order response dict from Binance.

        Raises:
            BinanceClientError: wraps any API/order/network exception,
                with the original error preserved as __cause__.
        """
        logger.info("REQUEST -> futures_create_order(%s)", _redact_and_stringify(params))
        try:
            response = self._client.futures_create_order(**params)
            logger.info(
                "RESPONSE <- orderId=%s status=%s executedQty=%s",
                response.get("orderId"),
                response.get("status"),
                response.get("executedQty"),
            )
            logger.debug("Full response payload: %s", response)
            return response
        except BinanceOrderException as exc:
            logger.error("Order rejected by Binance: %s", exc)
            raise BinanceClientError(f"Order rejected: {exc}") from exc
        except BinanceAPIException as exc:
            logger.error("Binance API error (code=%s): %s", getattr(exc, "code", "?"), exc)
            raise BinanceClientError(f"Binance API error: {exc}") from exc
        except BinanceRequestException as exc:
            logger.error("Network/request error while placing order: %s", exc)
            raise BinanceClientError(f"Network error while placing order: {exc}") from exc

    def get_order_status(self, symbol: str, order_id: int) -> dict:
        """Query the current status of a previously placed order."""
        try:
            logger.debug("REQUEST -> futures_get_order(symbol=%s, orderId=%s)", symbol, order_id)
            response = self._client.futures_get_order(symbol=symbol, orderId=order_id)
            logger.debug("RESPONSE <- %s", response)
            return response
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("Failed to fetch order status for orderId=%s: %s", order_id, exc)
            raise BinanceClientError(f"Failed to fetch order status: {exc}") from exc


def _redact_and_stringify(params: dict) -> str:
    """Log-friendly stringification of order params (nothing secret lives
    in order params, but kept as a single choke point in case that changes)."""
    return ", ".join(f"{k}={v}" for k, v in params.items())
