# Safety and Operations

## Non-negotiable architecture
The app is a monitoring/control-plane service. It must never be the sole safety mechanism for miners, pumps, cooling loops, power distribution, or fire protection.

Use independently engineered and certified:
- PLC / safety relay with fail-safe outputs
- correctly rated breakers, disconnects, grounding, and overcurrent protection
- temperature, flow, leak, smoke, and electrical sensors
- emergency stop and fire detection/suppression systems
- site-specific ventilation/cooling design and commissioning

A stale/missing sensor must be treated as unsafe. The API only reports an advisory state; it does not actuate or certify a shutdown.

## Mobile
Android is a dashboard/control client. Do not execute SHA-256 mining on the phone. Use low-frequency polling, exponential backoff, and no continuous background loops.

## Deployment
Store secrets in Railway Variables. Do not commit .env, pool credentials, private keys, seed phrases, or wallet recovery material. Rotate keys if exposed.
