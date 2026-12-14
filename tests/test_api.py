import pytest
from fastapi.testclient import TestClient

from app import create_app

@pytest.fixture
def client():
    return TestClient(create_app())

def test_reserve_success(client):
    r = client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 5})
    assert r.status_code == 201
    assert r.json() == {"id": "r1"}
def test_initial_state(client):
    r = client.get("/state")
    assert r.status_code == 200
    assert r.json() == {"available": {"A": 5}, "active_ids": []}

def test_cancel_success(client):
    client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 2})
    r = client.delete("/reservations/r1")
    assert r.status_code == 204
    assert r.content == b""
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}


@pytest.mark.parametrize(
    ("payload", "expected_status", "expected_code"),
    [
        ({"id": "r1", "sku": "A", "quantity": 1}, 409, "duplicate_id"),
        ({"id": "r2", "sku": "UNKNOWN", "quantity": 1}, 404, "unknown_sku"),
        ({"id": "r2", "sku": "A", "quantity": 0}, 422, "invalid_quantity"),
        ({"id": "r2", "sku": "A", "quantity": 6}, 409, "insufficient_stock"),
    ],
)
def test_reserve_business_errors(client, payload, expected_status, expected_code):
    client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 2})
    before = client.get("/state").json()

    r = client.post("/reservations", json=payload)
    assert r.status_code == expected_status
    assert r.json()["detail"] == expected_code
    assert client.get("/state").json() == before

def test_cancel_not_active(client):
    r = client.delete("/reservations/missing")
    assert r.status_code == 404
    assert r.json()["detail"] == "not_active"

def test_validation_errors_422(client):
    r1 = client.post("/reservations", json={"id": "r1", "sku": "A"})
    assert r1.status_code == 422

    r2 = client.post(
        "/reservations",
        content='{"id": ',
        headers={"Content-Type": "application/json"},
    )
    assert r2.status_code == 422

    r3 = client.post("/reservations", json={"id": "   ", "sku": "A", "quantity": 1})
    assert r3.status_code == 422

def test_control_scenario(client):
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}

    r1 = client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 3})
    assert r1.status_code == 201
    assert client.get("/state").json() == {"available": {"A": 2}, "active_ids": ["r1"]}

    r_fail = client.post("/reservations", json={"id": "r2", "sku": "A", "quantity": 4})
    assert r_fail.status_code == 409
    assert client.get("/state").json() == {"available": {"A": 2}, "active_ids": ["r1"]}

    r_del = client.delete("/reservations/r1")
    assert r_del.status_code == 204
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}

    r_dup = client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 1})
    assert r_dup.status_code == 409
    r2 = client.post("/reservations", json={"id": "r2", "sku": "A", "quantity": 4})
    assert r2.status_code == 201
    assert client.get("/state").json() == {"available": {"A": 1}, "active_ids": ["r2"]}

def test_app_config_env(tmp_path, monkeypatch):
    cfg = tmp_path / "custom_config.json"
    cfg.write_text('{"stock": {"B": 10, "C": 3}}', encoding="utf-8")
    monkeypatch.setenv("APP_CONFIG", str(cfg))

    custom_client = TestClient(create_app())
    r = custom_client.get("/state")
    assert r.status_code == 200
    assert r.json() == {"available": {"B": 10, "C": 3}, "active_ids": []}
