# Newborn Tracker

Monitors newly-listed Binance ETH options contracts and detects price reversals 2-4 days after listing.

## Local Setup

```bash
# Create virtualenv
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -e ".[dev]"

# Copy env file and set your Telegram chat ID
copy .env.example .env

# Run
python -m src.main
```

The app starts a health endpoint on port 8080 and runs three scheduled jobs:
- **Discover** (hourly): finds new ETH options listings on Binance EAPI
- **Snapshot** (15min): logs mark price, IV, OI for tracked contracts
- **Detect** (15min): scans for reversal patterns and sends Telegram alerts

All jobs only run between 10am-7pm ET.

## Health Check

```
GET http://localhost:8080/health
```

Returns:
```json
{"status": "ok", "tracked_contracts": 3, "last_snapshot_ts": "2026-05-23T14:30:00"}
```

## Tests

```bash
pytest tests/ -v
```

## Railway Deployment

1. Install Railway CLI: `npm i -g @railway/cli`
2. Login: `railway login`
3. Create project: `railway init`
4. Add Postgres plugin (provides `DATABASE_URL` automatically)
5. Set env vars:
   ```
   railway variables set TELEGRAM_BOT_TOKEN=<token>
   railway variables set TELEGRAM_CHAT_ID=<chat_id>
   ```
6. Deploy: `railway up`

The app deploys to Singapore (`asia-southeast1`) region per `railway.toml`.

## Reversal Detection Logic

A signal fires when ALL conditions are true for a tracked contract:

1. Premium spiked >= 3x from listing mark price
2. Current mark is 40%+ below peak
3. IV compressed 25%+ from peak
4. ETH spot moved < 1% in last 4 hours (stabilizing)
5. Contract has >= 12 hours until expiry
6. No prior alert sent for this symbol

### Backtesting

To backtest against historical snapshots, insert historical data into the `contracts` and `snapshots` tables, then call `check_reversal()` from `src.signals.reversal` with the appropriate parameters for each point in time.
