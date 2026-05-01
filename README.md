# Binance Futures Testnet Trading Bot

A clean, modular Python CLI application for placing orders on the **Binance Futures Testnet (USDT-M)**.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # package marker
│   ├── client.py            # Binance REST API wrapper (signing, sending, error handling)
│   ├── orders.py            # order placement logic + response formatting
│   ├── validators.py        # pure input validation (no I/O)
│   ├── logging_config.py    # rotating file + console logging setup
│   └── cli.py               # argparse CLI entry point
├── logs/                    # auto-created; trading_bot.log written here
├── README.md
└── requirements.txt
```

---

## Setup

### 1 — Get Testnet credentials

1. Visit <https://testnet.binancefuture.com>
2. Log in with GitHub OAuth
3. Go to **API Key** → generate a key pair
4. Note your **API Key** and **Secret Key**

### 2 — Install dependencies

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3 — Export credentials as environment variables

```bash
# macOS / Linux
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"

# Windows (PowerShell)
$env:BINANCE_API_KEY="your_api_key_here"
$env:BINANCE_API_SECRET="your_api_secret_here"
```

---

## Usage

All commands are run from the **project root** (`trading_bot/`).

### Place a MARKET order

```bash
python -m bot.cli place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order

```bash
python -m bot.cli place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 95000
```

### Place a STOP_MARKET order (bonus)

```bash
python -m bot.cli place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 90000
```

### List open orders

```bash
python -m bot.cli orders --symbol BTCUSDT
```

### Cancel an order

```bash
python -m bot.cli cancel --symbol BTCUSDT --order-id 123456789
```

### Get mark price

```bash
python -m bot.cli price --symbol BTCUSDT
```

### Enable verbose (DEBUG) logging to console

```bash
python -m bot.cli --verbose place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

---

## Sample Output

```
╔═══════════════════════════════════════════╗
║           ORDER REQUEST SUMMARY           ║
╠═══════════════════════════════════════════╣
║  Symbol     : BTCUSDT                     ║
║  Side       : BUY                         ║
║  Type       : MARKET                      ║
║  Quantity   : 0.01                        ║
╚═══════════════════════════════════════════╝

┌─────────────────────────────────────────┐
│           ORDER RESPONSE                │
├─────────────────────────────────────────┤
│  Order ID   : 3422651718               │
│  Symbol     : BTCUSDT                  │
│  Side       : BUY                      │
│  Type       : MARKET                   │
│  Status     : FILLED                   │
│  Orig Qty   : 0.01                     │
│  Exec Qty   : 0.01                     │
│  Avg Price  : 97345.20                 │
│  Price      : 0                        │
└─────────────────────────────────────────┘

✓  Order placed SUCCESSFULLY!
```

---

## Logging

Logs are written to `logs/trading_bot.log` (rotating, max 5 MB × 3 files).

Every log entry includes timestamp, level, module name, and message.  
API request payloads and full responses are logged at `DEBUG` level.  
Errors are logged at `ERROR` level with full context.

---

## Assumptions

- Only **USDT-M Futures Testnet** is targeted (`https://testnet.binancefuture.com`)
- Credentials are provided via environment variables (not hardcoded)
- `timeInForce` for LIMIT orders defaults to **GTC** (Good Till Cancelled)
- Quantity precision must be appropriate for the symbol (testnet is lenient)
- No `.env` file support by default — use shell exports or your IDE's run config

---

## Bonus Feature

**STOP_MARKET** order type is implemented as a third order type alongside MARKET and LIMIT.

---

## Requirements

- Python 3.10+
- `requests` library (see `requirements.txt`)