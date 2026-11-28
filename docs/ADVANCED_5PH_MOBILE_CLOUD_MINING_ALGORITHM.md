# Advanced 5 PH/s Mobile Cloud Mining Configuration

## Purpose
This specification defines a mobile control plane for a contracted or owned SHA-256 mining fleet. It is not a software-only hashrate generator. The system must not display configured or purchased hashrate as live mining unless independently observed pool shares support it.

## Capacity model
- Target operating hashrate: 5,000 TH/s (5 PH/s).
- Maximum configured ceiling: 10,000 TH/s (10 PH/s).
- Desired reserve: configurable; default 10% of target (500 TH/s).
- Effective hashrate: pool-observed rolling average, not contract headline.
- Capacity utilization: observed TH/s / configured ceiling TH/s.
- Target attainment: observed TH/s / target TH/s.
- Available contracted capacity: max(0, verified contracted TH/s - assigned TH/s).
- Assignment must never exceed verified contracted capacity.

## Allocation algorithm
Inputs:
- target_ths (default 5000)
- ceiling_ths (default 10000)
- verified_provider_capacity_ths
- provider_worker_capacity_ths[]
- worker_status[]
- worker_observed_hashrate_ths[]
- per-provider cost and contract constraints
- expected uptime and maintenance windows

Rules:
1. Reject target <= 0, ceiling < target, or any negative/unknown provider capacity.
2. Eligible workers must be active, contract-verified, and within contract limits.
3. Allocate only to eligible contracted workers. Never invent a worker or capacity.
4. Sort by operator-approved policy: reliability first, then effective cost per TH/s, then latency. Do not silently optimize for lowest price if reliability checks fail.
5. Assign min(worker capacity, remaining target plus reserve); stop when the verified assignment budget is exhausted.
6. Report shortfall explicitly: max(0, target + reserve - allocated TH/s).
7. Reconcile assigned capacity with pool-observed shares. Alert if pool-observed rolling hashrate falls below configurable threshold (default 90% of target for 30 minutes).
8. Never claim the 5 PH/s target is achieved until a configured observation window confirms it.

## Monitoring metrics
- Contracted capacity (TH/s)
- Assigned capacity (TH/s)
- Pool-observed 5-minute, 1-hour, and 24-hour hashrate
- Accepted/rejected/stale shares
- Uptime and worker heartbeat
- Cost per TH/s-day and electricity/hosting cost
- Estimated gross payout (clearly labelled estimate)
- Actual pool balance and payout records (source and timestamp)
- Provider outage and contract expiry

## Power and operating cost formulas
IT kW = hashrate_ths × efficiency_j_th / 1000
Facility kW = IT kW × PUE
Daily kWh = facility_kW × 24
Daily energy cost = daily_kWh × electricity_usd_kwh
Monthly energy cost = daily_energy_cost × 30
For hosted mining, use the contract's actual fee schedule; do not add on-site power cost if the contract already includes power, unless explicitly itemized.

Example at 5,000 TH/s, 9.5 J/TH, PUE 1.10:
IT load = 47.5 kW; facility load = 52.25 kW; energy = 1,254 kWh/day.
At 10,000 TH/s, same assumptions:
IT load = 95 kW; facility load = 104.5 kW; energy = 2,508 kWh/day.
These are illustrative engineering estimates only.

## Mobile application screens
1. Overview: target, ceiling, contracted capacity, observed hashrate, target attainment, system status.
2. Provider contracts: verified provider, contract ID/reference, start/end dates, capacity, fees, proof links. Do not store provider passwords in app preferences.
3. Worker allocation: active/disabled status, assigned TH/s, pool-observed TH/s, alerts.
4. Formula calculator: ASIC efficiency, PUE, electricity price, uptime, machine count, daily/monthly/annual energy cost.
5. Earnings: estimated earnings separated from actual pool balances and confirmed on-chain receipts.
6. Withdrawals: mainnet address validation, amount, fee estimate, net amount, destination confirmation, signed/broadcast/confirmed status.
7. Audit and alerts: append-only events, provider outage, low hashrate, stale shares, contract expiry.

## Withdrawal model
gross_btc = pool-reported withdrawable balance
pool_fee_btc = fee specified by pool contract
network_fee_sats = estimated_vsize_vb × fee_rate_sat_per_vb
network_fee_btc = network_fee_sats / 100000000
net_btc = gross_btc - pool_fee_btc - network_fee_btc

Reject if balance is unconfirmed/not withdrawable, net_btc <= 0, below pool minimum, below applicable dust threshold, or destination is not valid for Bitcoin mainnet. Re-estimate fee immediately before signing. Require explicit confirmation of amount, fee, and full destination address. Sign using a wallet/hardware signer controlled by the user. Do not store seed phrases/private keys or expose Bitcoin Core RPC publicly.

## Protocol connections
- Mining pool: Stratum V1/V2 or documented provider integration; pool worker credentials kept in a backend secret manager, never embedded in APK.
- Mainnet: self-hosted Bitcoin Core node on a private network, or user-controlled wallet broadcast interface. Use authenticated, private RPC; do not expose port 8332 to the public internet.
- Provider: use documented provider protocol or contract reporting export. Do not fabricate endpoints or credentials.
- Android: mobile dashboard communicates over HTTPS to the user's deployed backend. Mobile app is not itself a miner.

## Deployment gates
- Provider identity and contract verified.
- Demonstrated pool-observed shares and rolling hashrate.
- 5 PH/s capacity proven before target status changes to achieved.
- Mainnet address tests include invalid checksum, wrong network, unsupported script, and valid legacy/SegWit/Taproot cases.
- Withdrawal flow tested with small amount and human confirmation.
- Persistent database, audit logging, rate limits, authentication, and key rotation implemented.
- Security review and independent facility safety review completed.

## Current implementation status
This is a design specification only. The current repository does not yet have provider adapters, Stratum client, Bitcoin Core connection, persistent pool telemetry, or transaction signing/broadcast. Do not advertise live cloud mining or automatic payouts until those components are implemented and tested.
