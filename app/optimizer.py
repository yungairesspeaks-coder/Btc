"""Deterministic, bounded optimization functions for SATOSHI AI MINER.

All provider capacities and telemetry are operator-supplied. No external provider,
pool, geolocation, or hardware control is performed by this module.
"""
from __future__ import annotations

from math import sqrt
from statistics import mean, pstdev
from typing import Any


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def allocate_capacity(target_ths: float, providers: list[dict[str, Any]],
                      reserve_fraction: float = 0.05,
                      ceiling_ths: float = 10_000.0) -> dict[str, Any]:
    """Square-root weighted allocation, capped at each verified provider capacity."""
    if target_ths <= 0 or ceiling_ths <= 0:
        raise ValueError("target and ceiling must be positive")
    if not 0 <= reserve_fraction <= 0.5:
        raise ValueError("reserve_fraction must be between 0 and 0.5")
    target = min(target_ths * (1 + reserve_fraction), ceiling_ths)
    rows = []
    for p in providers:
        capacity = max(0.0, float(p.get("verified_capacity_ths", 0)))
        quality = _clamp(float(p.get("quality", 1)), 0, 1)
        latency_ms = max(0.0, float(p.get("latency_ms", 0)))
        cost = max(0.000001, float(p.get("cost_per_th_day", 1)))
        weight = quality / (1 + latency_ms / 1000) / cost
        rows.append({"id": str(p.get("id", "unnamed")), "capacity": capacity,
                     "weight": weight, "allocation": 0.0})
    remaining = min(target, sum(r["capacity"] for r in rows))
    active = [r for r in rows if r["capacity"] > 0 and r["weight"] > 0]
    while remaining > 1e-9 and active:
        denom = sum(sqrt(r["weight"]) for r in active)
        if denom <= 0:
            break
        proposed = {r["id"]: remaining * sqrt(r["weight"]) / denom for r in active}
        saturated = [r for r in active if proposed[r["id"]] >= r["capacity"] - r["allocation"]]
        if not saturated:
            for r in active:
                r["allocation"] += proposed[r["id"]]
            remaining = 0
        else:
            for r in saturated:
                add = r["capacity"] - r["allocation"]
                r["allocation"] += add
                remaining -= add
            active = [r for r in active if r not in saturated]
    assigned = sum(r["allocation"] for r in rows)
    return {
        "requested_target_ths": target_ths, "target_with_reserve_ths": target,
        "allocated_ths": round(assigned, 3), "unfilled_ths": round(max(0, target-assigned), 3),
        "capacity_verified": True, "providers": [
            {"provider_id": r["id"], "allocated_ths": round(r["allocation"], 3),
             "verified_capacity_ths": r["capacity"]} for r in rows],
        "status": "capacity_sufficient" if assigned >= target - 1e-6 else "capacity_shortfall",
    }


def forecast_hashrate(samples_ths: list[float], alpha: float = 0.35) -> dict[str, Any]:
    if not samples_ths or any(x < 0 for x in samples_ths):
        raise ValueError("at least one non-negative hashrate sample is required")
    if not 0 < alpha <= 1:
        raise ValueError("alpha must be in (0, 1]")
    ewma = float(samples_ths[0])
    for value in samples_ths[1:]:
        ewma = alpha * float(value) + (1-alpha) * ewma
    avg = mean(samples_ths)
    sigma = pstdev(samples_ths) if len(samples_ths) > 1 else 0.0
    return {"sample_count": len(samples_ths), "mean_ths": round(avg, 3),
            "ewma_ths": round(ewma, 3), "stddev_ths": round(sigma, 3),
            "lower_95_ths": round(max(0, ewma - 1.96*sigma), 3),
            "upper_95_ths": round(ewma + 1.96*sigma, 3),
            "note": "Descriptive interval from supplied samples; not a calibrated statistical guarantee."}


def geo_suitability(regions: list[dict[str, Any]],
                    weights: dict[str, float] | None = None) -> list[dict[str, Any]]:
    """Score operator-supplied regions; values are normalized 0..1, higher is better."""
    w = weights or {"energy": .35, "cooling": .25, "network": .15,
                    "grid": .10, "reliability": .15}
    keys = ("energy", "cooling", "network", "grid", "reliability")
    if any(k not in w or w[k] < 0 for k in keys) or sum(w[k] for k in keys) <= 0:
        raise ValueError("weights must be non-negative and include all five factors")
    total = sum(w[k] for k in keys)
    result = []
    for region in regions:
        vals = {k: _clamp(float(region.get(k, 0)), 0, 1) for k in keys}
        score = sum(vals[k] * w[k] for k in keys) / total
        result.append({"region_id": str(region.get("region_id", "unknown")),
                       "score": round(score, 4), "score_percent": round(score*100, 1),
                       "factors": vals})
    return sorted(result, key=lambda x: x["score"], reverse=True)


def power_cost(hashrate_ths: float, efficiency_j_th: float, pue: float,
               electricity_usd_kwh: float) -> dict[str, float]:
    if hashrate_ths < 0 or efficiency_j_th <= 0 or pue < 1 or electricity_usd_kwh < 0:
        raise ValueError("invalid power or cost input")
    it_kw = hashrate_ths * efficiency_j_th / 1000
    facility_kw = it_kw * pue
    daily_kwh = facility_kw * 24
    return {"it_power_kw": round(it_kw, 3), "facility_power_kw": round(facility_kw, 3),
            "daily_energy_kwh": round(daily_kwh, 2),
            "daily_energy_cost_usd": round(daily_kwh*electricity_usd_kwh, 2),
            "monthly_energy_cost_usd_30d": round(daily_kwh*electricity_usd_kwh*30, 2)}


def reliability_failover(providers: list[dict[str, Any]], reserve_ths: float = 0) -> dict[str, Any]:
    """Recommend failover only to healthy, explicitly verified spare capacity."""
    if reserve_ths < 0:
        raise ValueError("reserve_ths cannot be negative")
    healthy = []
    unavailable = []
    for p in providers:
        cap = max(0.0, float(p.get("verified_spare_ths", 0)))
        ok = bool(p.get("heartbeat_ok")) and bool(p.get("pool_connected")) and              bool(p.get("share_acceptance_ok")) and bool(p.get("telemetry_fresh"))
        if ok:
            healthy.append({"provider_id": str(p.get("id", "unnamed")), "spare_ths": cap})
        else:
            unavailable.append(str(p.get("id", "unnamed")))
    available = sum(x["spare_ths"] for x in healthy)
    return {"healthy_spare_ths": round(available, 3), "required_reserve_ths": reserve_ths,
            "reserve_satisfied": available >= reserve_ths,
            "eligible_failover_targets": healthy, "blocked_providers": unavailable,
            "action": "failover_recommendation_only" if available >= reserve_ths else "hold_and_escalate"}


def adaptive_recommendation(forecast: dict[str, Any], allocation: dict[str, Any],
                            energy_cost: dict[str, Any], reliability: dict[str, Any],
                            max_daily_cost_usd: float, shadow_mode: bool = True) -> dict[str, Any]:
    """Constrained recommendation policy; never sends commands to miners."""
    reasons = []
    if allocation["unfilled_ths"] > 0:
        reasons.append("verified_capacity_below_requested_target")
    if not reliability["reserve_satisfied"]:
        reasons.append("verified_failover_reserve_not_satisfied")
    if energy_cost["daily_energy_cost_usd"] > max_daily_cost_usd:
        reasons.append("daily_energy_cost_limit_exceeded")
    if forecast["lower_95_ths"] <= 0:
        reasons.append("forecast_uncertainty_or_zero_hashrate")
    status = "hold" if reasons else "eligible_for_operator_review"
    return {"mode": "shadow" if shadow_mode else "recommendation_only",
            "status": status, "reasons": reasons,
            "suggested_hashrate_ths": allocation["allocated_ths"],
            "forecast_ewma_ths": forecast["ewma_ths"],
            "daily_energy_cost_usd": energy_cost["daily_energy_cost_usd"],
            "automatic_hardware_changes": False,
            "operator_approval_required": True}
