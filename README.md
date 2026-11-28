# SATOSHI AI MINER

Bitcoin ASIC fleet monitoring and mining-operations dashboard starter.

> **Important:** This repository is a software starter, not a mining device, hosted-hashrate contract, pool account, or live mining deployment. Bitcoin SHA-256 hashing requires physical ASIC hardware or a separately verified hosted-mining service. A phone or Railway container cannot deliver petahash-scale mining.

## Included
- FastAPI backend: health, fleet sizing, safety evaluation, and observed payout records
- Conservative safety interlocks and audit-friendly payout status tracking
- Railway-compatible Docker configuration
- Environment-variable configuration; no secrets committed

## Quick start
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Open /docs for the API schema and /health for the health check.

## Railway
Deploy this repository as a Docker service. Set APP_API_KEY to a long random secret in Railway Variables. The app listens on Railway's PORT environment variable.

## Safety boundaries
- Monitoring/control-plane software only; not a mining engine.
- Never connect this API directly to high-voltage switching or safety-critical actuators.
- Hardware trips must be enforced by certified, independent PLCs, safety relays, breakers, and fire systems.
- Missing, stale, or unsafe sensor data must fail closed; this API does not replace qualified site engineering.
- Android is a dashboard only. Do not run proof-of-work mining on a phone.
- Never store seed phrases or private keys.

## Pool and payout integration
Stratum V1/V2 is a mining protocol, not a generic REST API. Configure a real pool and ASICs separately. Pool balances and payout schedules are controlled by the pool; this app can record observed transactions and confirmations but cannot force or guarantee a payout. No live pool connection is configured in this starter.

## 5 PH/s planning math
IT kW = (TH/s × J/TH) / 1000  
Facility kW = IT kW × PUE  
Daily kWh = Facility kW × 24

5 PH/s equals 5,000 TH/s of actual SHA-256 ASIC capacity. Hardware count, efficiency, uptime, PUE, power, cooling, and economics must be validated against real manufacturer quotes and site engineering.

## API
- GET /health
- GET /api/v1/fleet/estimate?hashrate_ths=5000&efficiency_j_th=9.5&pue=1.10&uptime=0.97&power_price_usd_kwh=0.08
- POST /api/v1/safety/evaluate
- POST /api/v1/payouts/observed
- GET /api/v1/payouts

If APP_API_KEY is configured, send it as X-API-Key for protected API routes. Health remains public for platform health checks.

## Status
Development starter only. No ASICs, pool credentials, wallet ownership verification, live payout automation, or production safety certification are included.
