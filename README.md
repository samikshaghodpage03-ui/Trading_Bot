# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small CLI trading bot that places MARKET and LIMIT orders on Binance
Futures Testnet, with clean separation between the API layer, order
logic, validation, and CLI, plus structured logging and error handling.

## Project structure

```
trading_bot/
  bot/
    __init__.py
    client.py         # Signed REST client for Binance Futures Testnet
    orders.py          # Order placement orchestration (validate -> call API -> log)
    validators.py      # Input validation, isolated and unit-testable
    config.py           # Config/env loading, constants
    logging_config.py   # Rotating file + console logger setup
  cli.py                # CLI entry point (argparse)
  sample_logs/           # Example log output format (see note inside)
  requirements.txt
  .env.example
  README.md
```

## How it works (architecture)

- **`bot/client.py`** — the only file that knows about HTTP and Binance's
  API. It builds HMAC-SHA256 signed requests, sends them with `requests`,
  and raises typed exceptions (`BinanceAPIError`, `BinanceNetworkError`)
  on failure. Direct REST calls were used (instead of `python-binance`)
  so the signing flow is fully transparent — swapping in
  `python-binance` later is a drop-in change limited to this file.
- **`bot/validators.py`** — validates symbol/side/type/quantity/price
  *before* any network call is made, raising `ValidationError` with a
  clear message.
- **`bot/orders.py`** — the orchestration layer: validates input, logs a
  request summary, calls the client, catches and logs any error, and
  returns a simple `OrderResult` object.
- **`cli.py`** — parses CLI args, prints the order summary and response,
  and returns a proper exit code (0 success / 1 failure) so it's
  scriptable.
- **`bot/logging_config.py`** — every request, response, and error is
  logged to `logs/trading_bot.log` (rotating, so it won't grow forever)
  and to the console at INFO level.

## Setup

### 1. Create a Binance Futures Testnet account
1. Go to https://testnet.binancefuture.com
2. Log in with a GitHub account (this is how the testnet portal
   authenticates — no real Binance account or KYC needed).
3. Once logged in, you'll see a demo USDT-M futures balance already
   credited to your testnet account.

### 2. Generate API credentials
1. On the testnet site, find **API Key** (usually a "Generate HMAC_SHA256
   Key" panel on the dashboard).
2. Generate a new key pair. Copy both the **API Key** and **Secret Key**
   immediately — the secret is shown only once.

### 3. Install dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configure credentials
```bash
cp .env.example .env
```
Edit `.env` and paste your testnet key/secret:
```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```
(`.env` is gitignored — never commit real keys.)

## How to run

### Place a MARKET order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

### Bonus: STOP_MARKET order
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000
```

Every run prints an order request summary, the raw response fields
(`orderId`, `status`, `executedQty`, `avgPrice`), and a clear
success/failure line — and writes the full request/response/error trail
to `logs/trading_bot.log`.

### Example console output
```
============================================================
ORDER REQUEST
============================================================
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Quantity    : 0.01
  Price       : -
  Stop Price  : -
============================================================

ORDER RESPONSE
============================================================
  Status       : SUCCESS
  Order ID     : 3103421
  Order Status : FILLED
  Executed Qty : 0.01
  Avg Price    : 60123.40
============================================================
```

## Error handling covered

- **Invalid input** — caught by `bot/validators.py` before any API call
  (empty/bad symbol, invalid side/type, non-numeric or non-positive
  quantity, missing price for LIMIT, missing stop price for STOP orders).
- **API errors** — non-200 responses from Binance (bad symbol, invalid
  quantity precision, insufficient testnet balance, invalid signature,
  etc.) are caught, logged with the returned Binance error code/message,
  and surfaced as a clean failure — the program never crashes with a raw
  traceback for these.
- **Network failures** — timeouts, DNS issues, connection resets are
  caught separately (`BinanceNetworkError`) and logged distinctly from
  API-level errors.
- **Missing credentials** — checked at startup with a clear message
  rather than failing deep inside a request.

## Logging

- Location: `logs/trading_bot.log` (rotates at 2MB, keeps 3 backups).
- Every request logs method, endpoint, and params (API key/signature are
  redacted, never written to disk).
- Every response logs status code and raw body.
- Every failure (validation, API, network, unexpected) is logged with
  context before the CLI reports it to the user.
- `sample_logs/` contains **illustrative** examples of the exact log
  format for one MARKET and one LIMIT order. They're labeled as examples
  because they weren't generated against live Binance servers in this
  environment — run the two commands above with your own testnet keys to
  produce the real log file to submit, then copy the relevant lines from
  `logs/trading_bot.log` into your submission (or submit the whole file).

## Assumptions

- Binance Futures Testnet (USDT-M), not Spot Testnet.
- Direct signed REST calls via `requests` were chosen over
  `python-binance` for transparency and fewer moving dependency parts;
  the task explicitly allows either.
- `quantity`/`price` precision (step size, tick size) is assumed to
  match what the testnet account's default leverage/margin mode
  allows for the given symbol — Binance will reject orders that violate
  `LOT_SIZE`/`PRICE_FILTER` rules for that symbol, and this is surfaced
  as a normal `BinanceAPIError` rather than pre-validated against
  `exchangeInfo` (out of scope for a "simplified" bot, but
  `client.get_exchange_info()` is already exposed if you want to extend
  validation).
- Default `timeInForce` for LIMIT/STOP orders is `GTC`, overridable via
  `--time-in-force`.
- One-way position mode is assumed (no `positionSide` param sent); if
  your testnet account is in hedge mode, add `positionSide` to
  `create_order()` in `client.py`.

## Bonus implemented

- **Third order type**: `STOP_MARKET` (stop-loss style order — triggers
  a market order once `stopPrice` is touched).

## Possible extensions (not implemented, noted for transparency)

- Pre-validation against live `exchangeInfo` filters (lot size, tick
  size, min notional).
- OCO / TWAP / Grid order types.
- Order status polling / cancel command.
- Unit tests for `bot/validators.py` (pure functions, easy to test).