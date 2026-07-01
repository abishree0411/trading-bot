# Trading Bot — Binance Futures Demo Trading (USDT-M)

A structured Python CLI application for placing **Market**, **Limit**, and
**Stop-Limit** orders on Binance Futures Demo Trading (USDT-M), built with
clean separation of concerns, full input validation, structured logging,
and robust error handling.

Tested end-to-end against a real Binance Demo Trading account — see
`logs/trading_bot.log` for genuine request/response evidence from all
three order types.

---

## Features

- **Three order types**: Market, Limit, and Stop-Limit (bonus feature)
- **Full input validation** for symbol, side, order type, quantity, price,
  and stop price, with clear error messages
- **Structured logging** — every request, response, and error is written
  to a rotating log file for auditability
- **Clean error handling** — invalid input, missing credentials, API
  rejections, and network errors are each caught and reported distinctly
- **Dry-run mode** to validate an order without sending it
- **Unit-tested** validation layer (21 tests)

---

## Project structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py            # Binance API wrapper — the only module that talks to the network
│   ├── orders.py             # Order-placement business logic
│   ├── validators.py         # CLI input validation
│   └── logging_config.py     # Centralized logging setup (console + rotating file)
├── scripts/
│   └── generate_demo_logs.py # Offline demo runner (no network required)
├── tests/
│   └── test_validators.py    # Unit tests for the validation layer
├── logs/
│   └── trading_bot.log       # Real request/response log from live runs
├── cli.py                    # CLI entry point (argparse)
├── requirements.txt
├── .env.example
├── LICENSE
└── README.md
```

The codebase is deliberately layered:

| Module | Responsibility |
|---|---|
| `client.py` | The only module that talks to Binance. Every outbound request and inbound response/error is logged here. |
| `orders.py` | Translates a validated order request into Binance API parameters and normalizes the response for display. Contains no CLI or print logic. |
| `validators.py` | Pure input validation with no network or logging side effects — fully unit-testable in isolation. |
| `cli.py` | Wires the above together; the only module that talks to the terminal. |

---

## Setup

### 1. Create/log into a Binance account and open Demo Trading

Binance's futures sandbox now runs through **Demo Trading**
(`demo.binance.com`), using a regular Binance account rather than a
separate testnet-only login.

1. Go to [demo.binance.com](https://demo.binance.com) (or open
   binance.com and switch to "Demo Trading" from the account menu).
2. Log in with Google, Apple, or email — or create a free account if you
   don't have one. No identity verification is required for Demo Trading.
3. You'll land on a "DEMO TRADING" labeled interface with a virtual USDT
   futures balance already provided.

### 2. Generate API credentials

1. While on `demo.binance.com`, open **Account → API Management**.
2. Click **Create API**, and give it a label (e.g. `trading-bot`).
3. Copy the **API Key** and **Secret Key** immediately — the secret is
   shown only once.
4. Confirm **Enable Futures** is checked among the API restrictions.

### 3. Configure credentials locally

Copy the example env file and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_TESTNET_API_KEY=your_demo_api_key_here
BINANCE_TESTNET_API_SECRET=your_demo_api_secret_here
```

Then load them into your shell before running the CLI.

**macOS / Linux:**
```bash
export $(grep -v '^#' .env | xargs)
```

**Windows (PowerShell):**
```powershell
Get-Content .env | ForEach-Object {
  if ($_ -match '^\s*([^#][^=]*)=(.*)$') {
    [System.Environment]::SetEnvironmentVariable($matches[1].Trim(), $matches[2].Trim())
  }
}
```

### 4. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Requires Python 3.10+ (uses `X | None` type hints).

---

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
  --quantity 0.01 --price 56000 --stop-price 56800
```

> **Note:** for a SELL Stop-Limit, `stop-price` must sit **below** the
> current market price (it's designed to trigger on a price drop).
> Binance rejects a stop price above market with error `-2021: Order
> would immediately trigger`.

### Validate without sending (dry run)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
```

Every run prints:
1. The order request summary
2. The order response (`orderId`, `status`, `executedQty`, `avgPrice`)
3. A clear `[SUCCESS]` or `[FAILED]` message

**Exit codes:** `0` success · `1` invalid input · `2` client/API/network error

All requests, responses, and errors are appended to `logs/trading_bot.log`
(rotated at 2 MB, 5 backups kept).

---

## Handling Binance's two order-response formats

Binance recently migrated conditional orders (Stop / Stop-Limit) to a
separate **Algo Service**, which returns a different response shape than
regular Market/Limit orders:

| Field | Market / Limit | Stop-Limit (Algo) |
|---|---|---|
| ID | `orderId` | `algoId` |
| Status | `status` | `algoStatus` |
| Fill quantity | `executedQty` | *(not applicable — order hasn't triggered yet)* |
| Fill price | `avgPrice` | *(not applicable)* |

`orders.py` normalizes both shapes into one consistent `OrderResult`, so
the CLI and logging layers don't need to know which order type produced
the response.

---

## Running the tests

```bash
python -m pytest tests/ -v
```

21 unit tests cover symbol, side, order type, quantity, price, and
stop-price validation, including required-vs-optional field logic per
order type.

---

## Offline demo script (no network required)

`scripts/generate_demo_logs.py` runs the exact same
validate → build params → log → respond pipeline as `cli.py`, with the
network call mocked out. Every log line it produces is tagged
`[SIMULATED]` so it's never mistaken for a genuine response. Useful for
inspecting the pipeline in sandboxed environments without live
credentials or network access:

```bash
python scripts/generate_demo_logs.py
```

The log evidence included in this repository (`logs/trading_bot.log`) is
from **real runs** against a live Binance Demo Trading account, not this
script.

---

## Assumptions

- Orders are placed on **USDT-M Futures** only (not Coin-M, not Spot).
- LIMIT orders use `timeInForce=GTC` (Good-Till-Cancelled), since the
  brief didn't specify a time-in-force policy.
- Quantity and price precision/step-size filters (`LOT_SIZE`,
  `PRICE_FILTER`, etc.) are enforced by Binance itself; the bot validates
  that values are positive numbers and relies on the exchange to reject
  out-of-range or wrong-precision values with a clear API error, which is
  caught and logged.
- The bonus order type implemented is **Stop-Limit** (Binance's `STOP`
  order type), chosen because it reuses the existing Limit price/quantity
  validation with one additional field (`stopPrice`), keeping the
  codebase small and consistent.
- Credentials are read from environment variables rather than CLI flags
  or a config file, to avoid ever printing or logging secrets by accident.

---

## Error handling summary

| Failure mode | Where it's caught | User sees |
|---|---|---|
| Bad/missing CLI input | `validators.py` | `[INVALID INPUT] ...` |
| Missing/invalid API credentials | `client.py` | `[CONNECTION ERROR] ...` |
| Binance rejects the order | `client.py` / `orders.py` | `[FAILED] ...` |
| Network/timeout issue | `client.py` | `[FAILED] ...` |

All of the above are also written to `logs/trading_bot.log` with full
timestamp, level, and message context.

---

## License

MIT — see [LICENSE](./LICENSE).
