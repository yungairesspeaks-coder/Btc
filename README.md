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


## Six-algorithm optimizer

The optimization engine is implemented in `app/optimizer.py` and exposed through protected FastAPI routes:

- `POST /api/v1/optimizer/allocate` — square-root weighted provider allocation, bounded by supplied verified capacity
- `POST /api/v1/optimizer/forecast` — EWMA hashrate forecast and descriptive variability range
- `POST /api/v1/optimizer/geo-score` — normalized operator-supplied energy, cooling, network, grid, and reliability scoring
- `POST /api/v1/optimizer/power-cost` — IT/facility power and electricity cost
- `POST /api/v1/optimizer/reliability` — healthy spare-capacity and failover eligibility assessment
- `POST /api/v1/optimizer/dashboard` — combined six-algorithm output for the Android dashboard

The Android starter is in `app/src/main/java/com/yungaires/satoshi/MainActivity.kt`. It sends an HTTPS request to the combined dashboard endpoint. Enter the deployed API base URL, API key, target, **verified available capacity**, latest measured hashrate, ASIC efficiency, PUE, and electricity price. API key is held only in the current screen/session and is not persisted by the app.

### Example dashboard request

```json
{
  "target_ths": 5000,
  "ceiling_ths": 10000,
  "reserve_fraction": 0.05,
  "providers": [
    {
      "id": "provider-a",
      "verified_capacity_ths": 6000,
      "quality": 0.98,
      "latency_ms": 45,
      "cost_per_th_day": 1.0
    }
  ],
  "hashrate_samples_ths": [4800, 4900, 5000],
  "alpha": 0.35,
  "regions": [],
  "efficiency_j_th": 9.5,
  "pue": 1.10,
  "electricity_usd_kwh": 0.08,
  "reliability_providers": [],
  "reserve_ths": 0,
  "max_daily_cost_usd": 1000000,
  "shadow_mode": true
}
```

### Run tests

```bash
pytest -q
```

Geo scores must be supplied by the operator or a separately integrated, permissioned data source. The Android starter currently displays the combined JSON response; it does not yet have live provider discovery, Stratum pool telemetry, a map, or controls for ASICs. The sample provider in the app is an input placeholder, not proof of a real provider contract. Set its capacity to zero until independently verified capacity is available.
