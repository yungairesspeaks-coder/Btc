import pytest

from app.optimizer import (
    allocate_capacity, forecast_hashrate, geo_suitability, power_cost,
    reliability_failover, adaptive_recommendation,
)


def test_sqrt_allocator_caps_and_redistributes():
    result = allocate_capacity(100, [
        {"id": "a", "verified_capacity_ths": 20, "quality": 1, "latency_ms": 0, "cost_per_th_day": 1},
        {"id": "b", "verified_capacity_ths": 100, "quality": 1, "latency_ms": 0, "cost_per_th_day": 1},
    ], reserve_fraction=0, ceiling_ths=1000)
    allocations = {p["provider_id"]: p["allocated_ths"] for p in result["providers"]}
    assert allocations["a"] == 20
    assert allocations["b"] == 80
    assert result["unfilled_ths"] == 0


def test_allocator_reports_capacity_shortfall():
    result = allocate_capacity(5000, [{"id": "x", "verified_capacity_ths": 100}], .05, 10000)
    assert result["status"] == "capacity_shortfall"
    assert result["allocated_ths"] == 100


def test_forecast_ewma():
    result = forecast_hashrate([100, 200, 300], alpha=.5)
    assert result["ewma_ths"] == 225
    assert result["sample_count"] == 3


def test_geo_scores_sort_best_first():
    result = geo_suitability([
        {"region_id": "low", "energy": .2, "cooling": .2, "network": .2, "grid": .2, "reliability": .2},
        {"region_id": "high", "energy": 1, "cooling": 1, "network": 1, "grid": 1, "reliability": 1},
    ])
    assert result[0]["region_id"] == "high"
    assert result[0]["score"] == 1


def test_power_cost_5ph_example():
    result = power_cost(5000, 9.5, 1.1, .08)
    assert result["it_power_kw"] == 47.5
    assert result["facility_power_kw"] == 52.25
    assert result["daily_energy_kwh"] == 1254
    assert result["daily_energy_cost_usd"] == 100.32


def test_failover_requires_all_health_flags():
    result = reliability_failover([
        {"id": "ready", "verified_spare_ths": 50, "heartbeat_ok": True,
         "pool_connected": True, "share_acceptance_ok": True, "telemetry_fresh": True},
        {"id": "stale", "verified_spare_ths": 1000, "heartbeat_ok": True,
         "pool_connected": True, "share_acceptance_ok": True, "telemetry_fresh": False},
    ], 40)
    assert result["reserve_satisfied"] is True
    assert [x["provider_id"] for x in result["eligible_failover_targets"]] == ["ready"]
    assert "stale" in result["blocked_providers"]


def test_adaptive_controller_holds_on_cost_and_reserve():
    allocation = {"allocated_ths": 100, "unfilled_ths": 10}
    forecast = {"ewma_ths": 90, "lower_95_ths": 1}
    cost = {"daily_energy_cost_usd": 500}
    reliability = {"reserve_satisfied": False}
    result = adaptive_recommendation(forecast, allocation, cost, reliability, 100)
    assert result["status"] == "hold"
    assert result["automatic_hardware_changes"] is False


def test_fastapi_dashboard_endpoint_requires_auth_only_if_configured(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.setattr("app.main.API_KEY", "")
    client = TestClient(app)
    response = client.post("/api/v1/optimizer/dashboard", json={
        "providers": [{"id": "demo-provider", "verified_capacity_ths": 6000}],
        "hashrate_samples_ths": [4000, 4200],
        "reliability_providers": [{"id": "demo-provider", "verified_spare_ths": 500,
            "heartbeat_ok": True, "pool_connected": True, "share_acceptance_ok": True,
            "telemetry_fresh": True}],
        "reserve_ths": 100,
    })
    assert response.status_code == 200
    assert response.json()["algorithms"]["capacity_allocator"]["allocated_ths"] > 0
