"""
trading_bot.bot
----------------
Core package for the simplified Binance Futures Testnet trading bot.

Modules:
    client.py           -> thin wrapper around the Binance Futures Testnet REST API
    orders.py            -> order-placement business logic (Market / Limit / Stop-Limit)
    validators.py        -> CLI input validation
    logging_config.py    -> centralized logging setup (console + rotating file)
"""

__version__ = "1.0.0"
