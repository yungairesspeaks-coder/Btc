# 5 PH/s Cloud Mining and Mainnet Withdrawal Architecture

## Product goal
SATOSHI AI MINER is a mining operations dashboard and payout-routing coordinator. A 5 PH/s target is a capacity target, not a capability created by this software. The target must be backed by a verifiable hosted-hashrate agreement or owned ASIC fleet and independently observed pool shares.

## Required real-world components
1. Contracted SHA-256 hashrate provider or ASIC fleet totaling 5,000 TH/s.
2. Mining pool account and worker credentials, connected using the pool's supported Stratum V1/V2 protocol. Stratum distributes work and accepts share submissions; it is not an ordinary REST API.
3. A Bitcoin Core full node operated by the user, or another trusted independently operated Bitcoin node, for mainnet transaction and confirmation verification.
4. A payout wallet controlled by the user. The app must never collect seed phrases or private keys.

## No-third-party-API mode
"Without an API" can mean avoiding third-party wallet aggregation APIs. It cannot mean no network protocol at all: mining needs Stratum or equivalent pool communication, and mainnet verification needs a Bitcoin node or trusted node interface. A self-hosted Bitcoin Core node can expose JSON-RPC only on a private, authenticated network; never expose RPC credentials or port 8332 publicly.

## 5 PH/s planning formulas
- Target hashrate: 5 PH/s = 5,000 TH/s = 5,000,000 GH/s.
- ASIC count: ceil(5,000 TH/s / verified per-machine TH/s).
- IT load (kW): 5,000 TH/s × ASIC efficiency (J/TH) / 1,000.
- Facility load (kW): IT load × measured PUE.
- Daily energy (kWh): facility load × 24.
- Daily electricity cost: daily kWh × contracted USD/kWh.
- Effective hashrate: observed hashrate over a defined window; do not substitute the nameplate target.
- Pool payout estimate: use the pool's actual payout method, fee schedule, share accounting, minimum payout, and settlement records. Do not present a formula as guaranteed BTC income.

Example only at 9.5 J/TH and PUE 1.10: IT load = 47.5 kW; facility load = 52.25 kW; daily energy = 1,254 kWh. This excludes site-specific derating and must be validated by the hardware and facility operator.

## Bitcoin mainnet address support
For Bitcoin mainnet only, accept and validate standard on-chain destination formats supported by the chosen Bitcoin library/node:
- Legacy P2PKH: starts with 1
- P2SH: starts with 3
- Native SegWit P2WPKH/P2WSH: starts with bc1q
- Taproot P2TR: starts with bc1p

Do not claim that one Bitcoin address works across every chain or wallet network. Do not silently convert addresses or route BTC to an unrelated chain. Testnet and signet addresses must be rejected in mainnet mode. Address validation is not proof that the user controls the destination.

## Withdrawal workflow (safe-by-default)
1. Import payout balance and payout history from the mining pool's authenticated source, or reconcile against independently verified on-chain transactions.
2. Calculate gross available BTC, pool/platform fees, estimated miner fee in sat/vB, and net BTC. Show all values and the source/time of each value.
3. Check pool minimum, available confirmed balance, dust limits, and user-configured limits.
4. Display the exact BTC amount, network fee, and destination address; require explicit user confirmation for every withdrawal.
5. Construct a transaction using a wallet controlled by the user. Sign locally in that wallet or with a hardware wallet. Never send private keys, seed phrases, or raw signing secrets to Railway or the Android app.
6. Broadcast the signed transaction through the user's Bitcoin Core node (or wallet's own broadcast mechanism), then verify txid and confirmations independently.
7. Record status as prepared, signed, broadcast, confirmed, failed, or needs review. Never mark a payout complete merely because a request was submitted.

## Fee and net-amount formulas
- fee_sats = estimated_vsize_vB × chosen_fee_rate_sat_per_vB.
- fee_btc = fee_sats / 100,000,000.
- net_btc = gross_btc - pool_fee_btc - fee_btc.
- Reject if net_btc <= 0, below the pool/wallet minimum, or below the applicable dust threshold.
- Recalculate the fee immediately before signing; mempool fee estimates change.
- If a pool pays directly to a configured wallet address, the pool controls payout timing and minimums. This app cannot force a pool withdrawal.

## Security requirements
- No custody of customer BTC, no seed storage, no private-key storage, no seed phrase entry screens.
- Never expose Bitcoin Core RPC to the public internet. Use network isolation, authentication, firewalling, and least privilege.
- Use a hardware wallet or established wallet software for signing.
- Require explicit human confirmation and address allowlisting for withdrawals; no unattended bulk transfers.
- Use idempotency keys and an append-only audit log for payout events.
- Show mainnet/testnet network clearly on every wallet and withdrawal screen.
- A third-party cloud-mining provider must be verified for legal identity, contract terms, hashrate delivery, pool evidence, payout rules, and independent reputation before funds are sent. Guaranteed-return claims are a red flag.

## Current repository status
The existing FastAPI starter only estimates fleet power, evaluates advisory sensor conditions, and stores user-submitted observed payout records in memory. It does not connect to a mining pool, Bitcoin Core, a wallet, or a cloud-hashrate provider. Railway deployment and Android APK build are separate steps and are not confirmed by this document.
