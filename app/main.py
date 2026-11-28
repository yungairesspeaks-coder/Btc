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
