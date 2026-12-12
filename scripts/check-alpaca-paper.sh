#!/usr/bin/env bash
# Read-only Alpaca PAPER connectivity check: GET /v2/account and /v2/clock only.
# Keys come from env (ALPACA_API_KEY, ALPACA_SECRET_KEY); never printed. No orders.
set -euo pipefail
: "${ALPACA_API_KEY:?export ALPACA_API_KEY (paper key)}" "${ALPACA_SECRET_KEY:?export ALPACA_SECRET_KEY (paper secret)}"
BASE="https://paper-api.alpaca.markets/v2"   # hardcoded paper endpoint
get() { curl -sS --fail-with-body -H "APCA-API-KEY-ID: $ALPACA_API_KEY" -H "APCA-API-SECRET-KEY: $ALPACA_SECRET_KEY" "$BASE/$1"; }
if command -v jq >/dev/null; then
  get account | jq '{status, account_number: (.account_number|.[0:3]+"***"), currency, cash, equity, buying_power, trading_blocked, account_blocked}'
  get clock | jq .
else
  get account >/dev/null && echo "account: OK"; get clock; echo
fi
echo "Paper connectivity OK (read-only)."
