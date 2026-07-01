# Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application for placing **Market**, **Limit**,
and **Stop-Limit** orders on the Binance Futures Testnet, with input
validation, structured logging, and clean error handling.

## Project structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py            # Binance Futures Testnet API wrapper (all network calls live here)
│   ├── orders.py             # Order-placement business logic
│   ├── validators.py         # CLI input validation
│   └── logging_config.py     # Centralized logging setup (console + rotating file)
├── scripts/
│   └── generate_demo_logs.py # Offline demo — no network required, see note below
├── tests/
│   └── test_validators.py    # Unit tests for the validation layer
├── logs/
│   └── trading_bot.log       # Generated at runtime
├── cli.py                    # CLI entry point (argparse)
├── requirements.txt
├── .env.example
└── README.md
```

The layers are deliberately separated:
- **`client.py`** is the only module that talks to Binance. Everything it
  sends and receives is logged here.
- **`orders.py`** turns a validated request into the exact Binance API
  parameters and shapes the response for display — it has no argparse or
  print statements in it.
- **`validators.py`** is pure input validation with no network or logging
  side effects, so it's trivially unit-testable.
- **`cli.py`** wires the above together and is the only place that talks to
  the terminal.

## Setup

### 1. Create a Binance Futures Testnet account
1. Go to https://testnet.binancefuture.com
2. Register / log in with a GitHub account (Binance Testnet uses GitHub OAuth).
3. Once logged in, you'll be given demo USDT futures balance automatically.

### 2. Generate API credentials
1. On the Testnet site, open **API Key** (usually in the top-right menu).
2. Generate a new API Key / Secret pair.
3. Copy both values — the secret is only shown once.

### 3. Configure credentials locally
Copy the example env file and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env`:
```
BINANCE_TESTNET_API_KEY=your_testnet_api_key_here
BINANCE_TESTNET_API_SECRET=your_testnet_api_secret_here
```

Then export them into your shell before running the CLI:

```bash
export $(grep -v '^#' .env | xargs)
```

(Alternatively just `export BINANCE_TESTNET_API_KEY=...` and
`export BINANCE_TESTNET_API_SECRET=...` directly.)

### 4. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Requires Python 3.10+ (uses `X | None` type hints).

## How to run

### Market order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

### Stop-Limit order (bonus order type)
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \
  --quantity 0.01 --price 64000 --stop-price 64500
```

### Validate without sending (dry run)
Useful for checking input handling without touching the API:
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
```

Every run prints:
1. The order request summary
2. The order response (`orderId`, `status`, `executedQty`, `avgPrice`)
3. A clear `[SUCCESS]` or `[FAILED]` message

Exit codes: `0` success, `1` invalid input, `2` client/API/network error.

All requests, responses, and errors are appended to `logs/trading_bot.log`
(rotated at 2 MB, 5 backups kept).

## Running the tests

```bash
python -m pytest tests/ -v
```

## Note on the included log files / demo script

`scripts/generate_demo_logs.py` runs the **exact same** validate → build
params → log → respond pipeline as `cli.py`, but with the network call
mocked out — it never contacts Binance. This exists so the request/response
pipeline and logging can be inspected in sandboxed environments without
live API credentials or network access. Every log line it produces is
tagged `[SIMULATED]` so it's never mistaken for a genuine testnet response.

Run it with:
```bash
python scripts/generate_demo_logs.py
```

**To produce real log files from an actual Binance Futures Testnet
account** (the deliverable this assignment asks for), set your API
credentials as described in Setup and run `cli.py` directly for one
MARKET and one LIMIT order as shown above — real entries will be appended
to `logs/trading_bot.log` without the `[SIMULATED]` tag.

## Assumptions

- Orders are placed on **USDT-M Futures** only (not Coin-M, not Spot).
- LIMIT orders use `timeInForce=GTC` (Good-Till-Cancelled) since the
  assignment didn't specify a time-in-force policy.
- Quantity and price precision/step-size filters (`LOT_SIZE`,
  `PRICE_FILTER`, etc.) are enforced by Binance itself; the bot validates
  that values are positive numbers but relies on the exchange to reject
  out-of-range or wrong-precision values with a clear API error, which is
  caught and logged.
- The bonus order type implemented is **Stop-Limit** (Binance Futures
  order type `STOP`), chosen because it reuses the existing LIMIT
  price/quantity validation with one additional field (`stopPrice`),
  keeping the codebase small and consistent.
- Credentials are read from environment variables rather than CLI flags
  or a config file, to avoid ever printing/logging secrets by accident.

## Error handling summary

| Failure mode                       | Where it's caught      | User sees              |
|-------------------------------------|-------------------------|-------------------------|
| Bad/missing CLI input               | `validators.py`         | `[INVALID INPUT] ...`  |
| Missing/invalid API credentials     | `client.py`              | `[CONNECTION ERROR] ...` |
| Binance rejects the order           | `client.py` / `orders.py` | `[FAILED] ...`         |
| Network/timeout issue                | `client.py`              | `[FAILED] ...`         |

All of the above are also written to `logs/trading_bot.log` with full
context (timestamp, level, message).
