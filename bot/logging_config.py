"""
logging_config.py

Centralized logging configuration for the trading bot.

Design goals (per assignment requirements):
    - Every API request, response, and error must be logged to a file.
    - Logging must be *useful, not noisy* -> INFO for normal flow,
      DEBUG only for raw payloads, WARNING/ERROR for problems.
    - Console output stays human-readable; file output is detailed
      enough to audit exactly what was sent to Binance and what came back.

Usage:
    from bot.logging_config import setup_logger
    logger = setup_logger()
    logger.info("Something happened")
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_LOGGER_NAME = "trading_bot"
_CONFIGURED = False


def setup_logger(log_file: str = LOG_FILE, level: int = logging.INFO) -> logging.Logger:
    """
    Configure and return the shared application logger.

    Safe to call multiple times (e.g. once per CLI invocation) - handlers
    are only attached once to avoid duplicate log lines.

    Args:
        log_file: path to the log file. Directory is created if missing.
        level: minimum log level for the FILE handler. Console always
               shows INFO and above so the user isn't flooded with noise.

    Returns:
        A configured logging.Logger instance.
    """
    global _CONFIGURED

    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    logger = logging.getLogger(_LOGGER_NAME)

    if _CONFIGURED:
        return logger

    logger.setLevel(logging.DEBUG)  # capture everything; handlers filter what's shown/stored
    logger.propagate = False

    file_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    )

    # Rotating file handler: keeps log files from growing unbounded during dev/testing
    file_handler = RotatingFileHandler(
        log_file, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(file_formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    _CONFIGURED = True
    return logger


def get_logger() -> logging.Logger:
    """Return the already-configured logger, configuring it first if needed."""
    return setup_logger()
