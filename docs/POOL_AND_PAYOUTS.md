# Pool and Payout Integration

No pool is connected by default. A real integration requires the selected pool's documented endpoints, account authorization method, worker identity, and terms.

Stratum V1/V2 carries mining jobs and share submissions between ASIC miners and pools; it is not a general-purpose HTTP API. Pool account balances, payout thresholds, and payout schedules may be available only through authenticated pool account interfaces.

The pool controls whether and when it pays. This app cannot guarantee, force, or accelerate a payout. It can maintain an audit trail of observed transactions and confirmations. Production confirmation checks should query a trusted Bitcoin Core node or another independently trusted source.

Never request or store a wallet seed phrase/private key. Confirm destination address ownership and pool payout settings directly in the pool account.
