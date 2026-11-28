from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_fleet_estimate():
    response = client.get("/api/v1/fleet/estimate?hashrate_ths=5000&efficiency_j_th=9.5&pue=1.1&uptime=0.97")
    assert response.status_code == 200
    data = response.json()
    assert data["target_hashrate_phs"] == 5
    assert data["it_power_kw"] == 47.5
    assert data["estimated_facility_power_kw"] == 52.25


def test_safety_fails_closed_on_missing_sensors():
    response = client.post("/api/v1/safety/evaluate", json={})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "UNSAFE"
    assert "temperature_sensor_missing" in data["faults"]
    assert "coolant_flow_sensor_missing" in data["faults"]
