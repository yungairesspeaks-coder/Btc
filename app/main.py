from __future__ import annotations

import os
import hmac
from datetime import datetime, timezone
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Depends, Query
from pydantic import BaseModel, Field, ConfigDict

app = FastAPI(
    title="SATOSHI AI MINER",
    version="0.1.0",
    description="ASIC mining operations monitoring API. Not a miner or payout processor.",
)

API_KEY = os.getenv("APP_API_KEY", "").strip()


async def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if API_KEY and (not x_api_key or not hmac.compare_digest(x_api_key, API_KEY)):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


class SafetyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    miner_temp_c: float | None = Field(default=None, ge=-20, le=150)
    max_miner_temp_c: float = Field(default=85, gt=0, le=120)
    coolant_flow_l_min: float | None = Field(default=None, ge=0, le=10000)
    min_coolant_flow_l_min: float = Field(default=10, ge=0, le=10000)
    leak_detected: bool = False
    smoke_detected: bool = False
    electrical_fault: bool = False
    sensor_data_fresh: bool = True


class PayoutObserved(BaseModel):
    model_config = ConfigDict(extra="forbid")
    txid: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-fA-F]{64}$")
    amount_btc: float = Field(gt=0, le=21_000_000)
    destination_address: str = Field(min_length=14, max_length=100)
    confirmations: int = Field(default=0, ge=0)
    source: Literal["pool_report", "bitcoin_node", "manual_audit"] = "manual_audit"


payout_records: list[dict] = []


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "satoshi-ai-miner-api", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/api/v1/fleet/estimate", dependencies=[Depends(require_api_key)])
async def fleet_estimate(
    hashrate_ths: float = Query(default=5000, gt=0, le=10_000_000),
    efficiency_j_th: float = Query(default=9.5, gt=0, le=200),
    pue: float = Query(default=1.10, ge=1, le=3),
    uptime: float = Query(default=0.97, gt=0, le=1),
    power_price_usd_kwh: float = Query(default=0.08, ge=0, le=100),
    machine_hashrate_ths: float = Query(default=580, gt=0, le=100_000),
) -> dict:
    it_kw = hashrate_ths * efficiency_j_th / 1000
    facility_kw = it_kw * pue
    daily_kwh = facility_kw * 24
    return {
        "target_hashrate_ths": hashrate_ths,
        "target_hashrate_phs": hashrate_ths / 1000,
        "expected_average_hashrate_ths_at_uptime": hashrate_ths * uptime,
        "machine_count_rounded_up": int(-(-hashrate_ths // machine_hashrate_ths)),
        "assumed_machine_hashrate_ths": machine_hashrate_ths,
        "asic_efficiency_j_th": efficiency_j_th,
        "it_power_kw": round(it_kw, 3),
        "pue": pue,
        "estimated_facility_power_kw": round(facility_kw, 3),
        "estimated_daily_energy_kwh": round(daily_kwh, 2),
        "estimated_daily_energy_cost_usd": round(daily_kwh * power_price_usd_kwh, 2),
        "uptime_assumption": uptime,
        "note": "Planning estimate only; excludes real-world derating and must be validated with vendor/site data.",
    }


@app.post("/api/v1/safety/evaluate", dependencies=[Depends(require_api_key)])
async def evaluate_safety(payload: SafetyInput) -> dict:
    faults: list[str] = []
    if payload.miner_temp_c is None:
        faults.append("temperature_sensor_missing")
    elif payload.miner_temp_c >= payload.max_miner_temp_c:
        faults.append("miner_temperature_limit_exceeded")
    if payload.coolant_flow_l_min is None:
        faults.append("coolant_flow_sensor_missing")
    elif payload.coolant_flow_l_min < payload.min_coolant_flow_l_min:
        faults.append("coolant_flow_below_minimum")
    if payload.leak_detected:
        faults.append("coolant_leak_detected")
    if payload.smoke_detected:
        faults.append("smoke_detected")
    if payload.electrical_fault:
        faults.append("electrical_fault_detected")
    if not payload.sensor_data_fresh:
        faults.append("sensor_data_stale")
    return {
        "status": "SAFE" if not faults else "UNSAFE",
        "recommended_action": "continue_monitoring" if not faults else "request_independent_hardware_shutdown",
        "faults": faults,
        "critical_notice": "Advisory only. Independent certified safety hardware must perform and verify all protective trips.",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/v1/payouts/observed", dependencies=[Depends(require_api_key)])
async def record_observed_payout(payload: PayoutObserved) -> dict:
    record = {
        **payload.model_dump(),
        "status": "observed_unconfirmed" if payload.confirmations == 0 else "confirmations_observed",
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "verification_note": "Transaction details are user-supplied unless independently checked against a trusted Bitcoin node.",
    }
    payout_records.append(record)
    return record


@app.get("/api/v1/payouts", dependencies=[Depends(require_api_key)])
async def list_payouts() -> dict:
    return {"items": payout_records, "count": len(payout_records), "note": "In-memory demo storage; configure persistent database before production."}


# Six-algorithm optimization API. Inputs are explicitly supplied telemetry, not live integrations.
from . import optimizer as optimization


class ProviderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=80)
    verified_capacity_ths: float = Field(default=0, ge=0, le=10_000_000)
    quality: float = Field(default=1, ge=0, le=1)
    latency_ms: float = Field(default=0, ge=0, le=600_000)
    cost_per_th_day: float = Field(default=1, gt=0, le=1_000_000)


class AllocationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_ths: float = Field(default=5000, gt=0, le=10_000)
    reserve_fraction: float = Field(default=.05, ge=0, le=.5)
    ceiling_ths: float = Field(default=10_000, gt=0, le=10_000)
    providers: list[ProviderInput] = Field(default_factory=list, max_length=100)


class ForecastInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    samples_ths: list[float] = Field(min_length=1, max_length=1000)
    alpha: float = Field(default=.35, gt=0, le=1)


class RegionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    region_id: str = Field(min_length=1, max_length=80)
    energy: float = Field(ge=0, le=1)
    cooling: float = Field(ge=0, le=1)
    network: float = Field(ge=0, le=1)
    grid: float = Field(ge=0, le=1)
    reliability: float = Field(ge=0, le=1)


class GeoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    regions: list[RegionInput] = Field(default_factory=list, max_length=100)


class PowerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hashrate_ths: float = Field(ge=0, le=10_000)
    efficiency_j_th: float = Field(gt=0, le=200)
    pue: float = Field(ge=1, le=3)
    electricity_usd_kwh: float = Field(ge=0, le=100)


class ReliabilityProvider(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=80)
    verified_spare_ths: float = Field(default=0, ge=0, le=10_000_000)
    heartbeat_ok: bool = False
    pool_connected: bool = False
    share_acceptance_ok: bool = False
    telemetry_fresh: bool = False


class ReliabilityInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    providers: list[ReliabilityProvider] = Field(default_factory=list, max_length=100)
    reserve_ths: float = Field(default=0, ge=0, le=10_000)


class DashboardInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_ths: float = Field(default=5000, gt=0, le=10_000)
    ceiling_ths: float = Field(default=10_000, gt=0, le=10_000)
    reserve_fraction: float = Field(default=.05, ge=0, le=.5)
    providers: list[ProviderInput] = Field(default_factory=list, max_length=100)
    hashrate_samples_ths: list[float] = Field(default_factory=lambda: [0.0], min_length=1, max_length=1000)
    alpha: float = Field(default=.35, gt=0, le=1)
    regions: list[RegionInput] = Field(default_factory=list, max_length=100)
    efficiency_j_th: float = Field(default=9.5, gt=0, le=200)
    pue: float = Field(default=1.10, ge=1, le=3)
    electricity_usd_kwh: float = Field(default=.08, ge=0, le=100)
    reliability_providers: list[ReliabilityProvider] = Field(default_factory=list, max_length=100)
    reserve_ths: float = Field(default=0, ge=0, le=10_000)
    max_daily_cost_usd: float = Field(default=1_000_000, ge=0, le=100_000_000)
    shadow_mode: bool = True


@app.post("/api/v1/optimizer/allocate", dependencies=[Depends(require_api_key)])
async def optimizer_allocate(payload: AllocationInput) -> dict:
    return optimization.allocate_capacity(payload.target_ths, [p.model_dump() for p in payload.providers],
                                          payload.reserve_fraction, payload.ceiling_ths)


@app.post("/api/v1/optimizer/forecast", dependencies=[Depends(require_api_key)])
async def optimizer_forecast(payload: ForecastInput) -> dict:
    if any(x < 0 or x > 10_000_000 for x in payload.samples_ths):
        raise HTTPException(status_code=422, detail="Hashrate samples must be between 0 and 10,000,000 TH/s")
    return optimization.forecast_hashrate(payload.samples_ths, payload.alpha)


@app.post("/api/v1/optimizer/geo-score", dependencies=[Depends(require_api_key)])
async def optimizer_geo_score(payload: GeoInput) -> dict:
    return {"regions": optimization.geo_suitability([r.model_dump() for r in payload.regions]),
            "location_source": "operator_supplied_normalized_scores"}


@app.post("/api/v1/optimizer/power-cost", dependencies=[Depends(require_api_key)])
async def optimizer_power_cost(payload: PowerInput) -> dict:
    return optimization.power_cost(payload.hashrate_ths, payload.efficiency_j_th,
                                    payload.pue, payload.electricity_usd_kwh)


@app.post("/api/v1/optimizer/reliability", dependencies=[Depends(require_api_key)])
async def optimizer_reliability(payload: ReliabilityInput) -> dict:
    return optimization.reliability_failover([p.model_dump() for p in payload.providers],
                                             payload.reserve_ths)


@app.post("/api/v1/optimizer/dashboard", dependencies=[Depends(require_api_key)])
async def optimizer_dashboard(payload: DashboardInput) -> dict:
    if any(x < 0 or x > 10_000_000 for x in payload.hashrate_samples_ths):
        raise HTTPException(status_code=422, detail="Hashrate samples must be between 0 and 10,000,000 TH/s")
    allocation = optimization.allocate_capacity(payload.target_ths,
        [p.model_dump() for p in payload.providers], payload.reserve_fraction, payload.ceiling_ths)
    forecast = optimization.forecast_hashrate(payload.hashrate_samples_ths, payload.alpha)
    regions = optimization.geo_suitability([r.model_dump() for r in payload.regions])
    energy = optimization.power_cost(allocation["allocated_ths"], payload.efficiency_j_th,
                                     payload.pue, payload.electricity_usd_kwh)
    reliability = optimization.reliability_failover(
        [p.model_dump() for p in payload.reliability_providers], payload.reserve_ths)
    recommendation = optimization.adaptive_recommendation(
        forecast, allocation, energy, reliability, payload.max_daily_cost_usd, payload.shadow_mode)
    return {"engine": "satoshi-ai-optimizer-v1", "mode": "simulation_from_supplied_inputs",
            "algorithms": {"capacity_allocator": allocation, "hashrate_forecast": forecast,
                "geo_suitability": regions, "power_cost": energy,
                "reliability_failover": reliability, "adaptive_controller": recommendation},
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "notice": "Not connected to a live pool, miner fleet, provider API, GPS, or hardware controller."}
