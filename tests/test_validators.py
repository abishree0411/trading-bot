"""
Unit tests for bot.validators.

Run with:
    python -m pytest tests/ -v
or, if pytest isn't installed:
    python -m unittest discover tests
"""

import unittest
from decimal import Decimal

from bot.validators import (
    ValidationError,
    validate_order_request,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)


class TestValidateSymbol(unittest.TestCase):
    def test_valid_symbol_is_uppercased(self):
        self.assertEqual(validate_symbol("btcusdt"), "BTCUSDT")

    def test_empty_symbol_raises(self):
        with self.assertRaises(ValidationError):
            validate_symbol("")

    def test_invalid_characters_raise(self):
        with self.assertRaises(ValidationError):
            validate_symbol("BTC-USDT!")


class TestValidateSide(unittest.TestCase):
    def test_valid_sides(self):
        self.assertEqual(validate_side("buy"), "BUY")
        self.assertEqual(validate_side("SELL"), "SELL")

    def test_invalid_side_raises(self):
        with self.assertRaises(ValidationError):
            validate_side("HOLD")


class TestValidateOrderType(unittest.TestCase):
    def test_valid_types(self):
        self.assertEqual(validate_order_type("market"), "MARKET")
        self.assertEqual(validate_order_type("limit"), "LIMIT")
        self.assertEqual(validate_order_type("stop_limit"), "STOP_LIMIT")

    def test_invalid_type_raises(self):
        with self.assertRaises(ValidationError):
            validate_order_type("ICEBERG")


class TestValidateQuantity(unittest.TestCase):
    def test_valid_quantity(self):
        self.assertEqual(validate_quantity("0.01"), Decimal("0.01"))

    def test_zero_quantity_raises(self):
        with self.assertRaises(ValidationError):
            validate_quantity("0")

    def test_negative_quantity_raises(self):
        with self.assertRaises(ValidationError):
            validate_quantity("-1")

    def test_non_numeric_quantity_raises(self):
        with self.assertRaises(ValidationError):
            validate_quantity("abc")


class TestValidatePrice(unittest.TestCase):
    def test_required_and_missing_raises(self):
        with self.assertRaises(ValidationError):
            validate_price(None, required=True)

    def test_not_required_and_missing_returns_none(self):
        self.assertIsNone(validate_price(None, required=False))

    def test_valid_price(self):
        self.assertEqual(validate_price("65000.5", required=True), Decimal("65000.5"))

    def test_negative_price_raises(self):
        with self.assertRaises(ValidationError):
            validate_price("-5", required=True)


class TestValidateStopPrice(unittest.TestCase):
    def test_required_and_missing_raises(self):
        with self.assertRaises(ValidationError):
            validate_stop_price(None, required=True)

    def test_not_required_and_missing_returns_none(self):
        self.assertIsNone(validate_stop_price(None, required=False))


class TestValidateOrderRequest(unittest.TestCase):
    def test_market_order_does_not_require_price(self):
        result = validate_order_request("btcusdt", "buy", "market", "0.01")
        self.assertEqual(result["order_type"], "MARKET")
        self.assertIsNone(result["price"])

    def test_limit_order_requires_price(self):
        with self.assertRaises(ValidationError):
            validate_order_request("btcusdt", "buy", "limit", "0.01")

    def test_limit_order_with_price_succeeds(self):
        result = validate_order_request("btcusdt", "sell", "limit", "0.01", price="65000")
        self.assertEqual(result["price"], Decimal("65000"))

    def test_stop_limit_requires_stop_price(self):
        with self.assertRaises(ValidationError):
            validate_order_request(
                "btcusdt", "sell", "stop_limit", "0.01", price="64000"
            )


if __name__ == "__main__":
    unittest.main()
