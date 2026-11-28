# SATOSHI AI MINER — Six-Algorithm Adaptive Geo-Mining Architecture

## Executive engineering objective
Design a mobile-first control plane that can orchestrate up to 10,000 TH/s (10 PH/s) of independently verified SHA-256 cloud/ASIC hashrate, with a 5,000 TH/s (5 PH/s) initial operating target. This is orchestration software, not a hashrate generator. Real capacity must come from owned ASICs or enforceable hosted-hashrate contracts, and must be evidenced by pool-accepted shares.

"Geo-learning" means using permitted site/provider-region data (electricity tariff, climate normals/current cooling conditions, network latency, grid carbon intensity where available, local operating constraints) to recommend allocation. It must not mean covert geolocation or collecting precise phone location. Location can be manually selected by an operator or derived from provider/site metadata with consent.

## Capacity definitions and invariants
- 10,000 TH/s is the configured upper ceiling, not guaranteed delivered capacity.
- 5,000 TH/s is the initial observed-hashrate target.
- 1 PH/s = 1,000 TH/s.
- target_attainment = pool_observed_hashrate_ths / target_hashrate_ths.
- configured_utilization = assigned_verified_capacity_ths / configured_ceiling_ths.
- capacity_shortfall = max(0, target_hashrate_ths - verified_available_capacity_ths).
- Never count unverified provider marketing claims as available capacity.
- Never report target reached from worker assignment alone; require a rolling pool-observed window.

## Six optimization algorithms

### 1. Square-root weighted capacity allocator
Purpose: allocate a target across verified providers while reducing overconcentration.

For provider i:
- c_i = verified available capacity in TH/s
- q_i = reliability score in [0,1], based on observed uptime/share delivery
- l_i = normalized latency penalty in [0,1]
- k_i = normalized all-in cost per TH/s-day
- w_i = q_i × (1 - l_i) / max(k_i, epsilon)
- raw allocation a_i = T × sqrt(w_i) / sum_j(sqrt(w_j))
- final allocation x_i = min(c_i, a_i), then redistribute residual iteratively among providers with remaining capacity.
- T = min(target + reserve, sum_i c_i), reserve default 10% of target.
- Explicitly report unfilled residual if aggregate verified capacity is insufficient.

Square-root weighting is a heuristic to dampen extreme score differences; it does not prove optimality. Compare against linear weighting and equal allocation in simulation before production.

### 2. Hashrate forecasting (EWMA + uncertainty)
Use accepted shares and pool-reported worker hashrate, not dashboard estimates.
- EWMA_t = alpha × observed_t + (1-alpha) × EWMA_(t-1)
- alpha in (0,1], default 0.25 for 5-minute samples.
- shortfall_t = max(0, target - EWMA_t)
- coefficient_of_variation = rolling_stddev / max(rolling_mean, epsilon)
- confidence band = EWMA ± z × rolling_stddev; choose z according to the desired statistical coverage and validate assumptions.
Flag under-delivery only after a configurable persistence window (e.g. 30 minutes) to avoid noisy false alerts.

### 3. Geo-energy and cooling suitability score
For region r, normalize each feature to [0,1]:
- e_r = electricity price suitability (lower price => higher score)
- c_r = cooling/climate suitability from permitted climate and facility data
- n_r = network latency suitability to selected pool endpoint
- g_r = grid carbon-intensity suitability, if operator chooses this objective
- u_r = provider reliability / contract evidence
Score:
G_r = beta_e e_r + beta_c c_r + beta_n n_r + beta_g g_r + beta_u u_r
where beta weights are nonnegative and sum to 1.
Reject any region lacking verified capacity, legal operating authorization, provider due diligence, or safety compliance. Never infer a facility's exact address from a phone.

### 4. Power, PUE, and cost optimizer
- IT_power_kW = hashrate_THs × efficiency_J_per_TH / 1000
- facility_power_kW = IT_power_kW × PUE
- energy_kWh_day = facility_power_kW × 24
- energy_cost_day = energy_kWh_day × electricity_USD_per_kWh
- hosted_cost_day = contracted_USD_per_TH_day × assigned_THs (or the exact contract's billing formula)
- total_cost_day = energy_cost_day + hosted_cost_day + network/operations costs, avoiding double-counting bundled power.
- cost_per_observed_TH_day = total_cost_day / max(pool_observed_THs, epsilon)
Run sensitivity ranges for efficiency, PUE, tariff, uptime, and contract price. A low electricity price is not enough if cooling, latency, reliability, or legal constraints fail.

### 5. Reliability-aware failover and reserve scheduler
- worker_health = heartbeat_ok AND pool_connection_ok AND share_acceptance_rate >= configured_minimum
- available_capacity = sum(capacity of healthy, verified workers)
- reserve_capacity = max(0, healthy_capacity - active_assignment)
- if worker failure occurs, reallocate only to verified healthy spare capacity.
- failover must respect provider limits, contract terms, regional safety constraints, and user-defined spend caps.
- circuit breaker: pause new assignments when telemetry is stale, provider status is unknown, cost exceeds cap, or pool share acceptance collapses.
This scheduler changes logical assignments only; physical switching and safety trips remain under independent certified controls.

### 6. Adaptive multi-objective learning controller
Use constrained contextual bandit or conservative model-predictive control, not an unconstrained black-box agent.
State vector: [observed_hashrate, accepted/rejected/stale shares, uptime, latency, tariff, PUE, cooling telemetry, provider status, contract constraints].
Actions: recommend allocation percentages among verified providers, within hard capacity and spend constraints.
Reward (example):
R = lambda_h × normalized_delivered_hashrate
    - lambda_c × normalized_cost
    - lambda_s × safety_violation_penalty
    - lambda_f × failure/latency_penalty
Safety constraints are hard constraints, not reward tradeoffs. Start in shadow mode (recommendations only), compare with fixed baseline, log decisions, then allow bounded operator-approved changes. Do not let a model bypass electrical, thermal, contractual, or withdrawal controls.

## Example scale calculations (illustrative only)
At 9.5 J/TH and PUE 1.10:
- 5,000 TH/s: IT power 47.5 kW; facility power 52.25 kW; energy 1,254 kWh/day.
- 10,000 TH/s: IT power 95 kW; facility power 104.5 kW; energy 2,508 kWh/day.
At 0.08 USD/kWh, illustrative energy cost is 100.32 USD/day at 5 PH/s and 200.64 USD/day at 10 PH/s. Actual site tariffs, demand charges, cooling, and contract terms may materially change costs.

ASIC count = ceil(target_THs / verified_machine_THs). For cloud capacity contracts, count only verified contract capacity, not assumed machines.

## "Find the wires": integration map
1. Provider capacity adapter: documented provider interface or authenticated contract reporting feed. Discover provider capabilities first; do not invent endpoints.
2. Mining pool telemetry: Stratum V1/V2 or provider-supported pool telemetry. Stratum is a mining protocol, not an API-free magic connection. Keep credentials server-side in a secrets manager.
3. Bitcoin mainnet verification: self-hosted Bitcoin Core node or a user-controlled wallet/node interface. Keep node RPC private, authenticated, firewalled, and never expose it publicly.
4. Android client: HTTPS dashboard to backend. No pool secrets, wallet seeds, or private keys embedded in APK.
5. Wallet withdrawals: wallet-controlled signing; app prepares an auditable withdrawal intent and the user confirms amount, fee, network, and full destination. Broadcast via user's node/wallet. Never store seed phrases/private keys.

## Withdrawal accounting (not a substitute for signing)
fee_sats = estimated_virtual_size_vB × fee_rate_sat_per_vB
fee_BTC = fee_sats / 100,000,000
net_BTC = withdrawable_pool_balance_BTC - pool_fee_BTC - fee_BTC
Reject negative/zero net, insufficient minimum, dust outputs, wrong-network addresses, stale balance, or unverified payout source. Re-estimate fees immediately before signing. Support mainnet address validation for legacy, P2SH, SegWit, and Taproot using a maintained Bitcoin library/node. Address format validation does not prove ownership.

## Data governance and geo-learning
- Use provider/site region metadata or operator-entered region; precise mobile GPS is not needed.
- Show data provenance, collection time, and confidence for every geographic feature.
- Use coarse regions for climate and tariff comparison; do not expose facility coordinates in analytics.
- Respect provider contract, local law, privacy rules, and data retention policy.
- Human operator approves region changes and spend increases.

## Implementation stages
1. Simulation using synthetic provider records and historical sample telemetry.
2. Read-only adapters for verified provider and pool data.
3. Shadow-mode optimizer with recommendations only.
4. Operator-approved bounded allocation and failover.
5. Mainnet wallet verification and user-signed small-value withdrawal test.
6. Security review, load tests, persistence, audit logging, disaster recovery, and operational sign-off.

## Truthful launch status
This document is a design specification. The repository's existing starter does not yet implement provider adapters, Stratum telemetry, geospatial datasets, adaptive learning, Bitcoin Core connectivity, persistent storage, or transaction signing/broadcast. No live 10 PH/s capacity or 5 PH/s mining has been established. A live system requires real provider contracts/hardware, pool share evidence, power/cooling capacity, and secure wallet infrastructure.
