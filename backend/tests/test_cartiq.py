import math
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.billing import bulk_discount_rate, category_tax_rate, effective_discount_rate
from app.services.inventory import compute_rop_from_stats

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def _login(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["counts"]["products"] >= 30

def test_rules_and_rop():
    assert float(bulk_discount_rate(10)) == 0.05 and float(bulk_discount_rate(20)) == 0.10
    assert float(category_tax_rate("Technology")) == 0.10
    assert round(float(effective_discount_rate(12, 10.0)), 4) == 0.145
    assert compute_rop_from_stats(2.0, 1.0, 4) == (math.ceil(3.3), 12)

def test_rbac_and_atomic_checkout(client):
    cash_h = _login(client, "cashier@cartiq.demo", "Cashier@123")
    adm_h = _login(client, "admin@cartiq.demo", "Admin@123")
    assert client.get("/api/dashboard/summary", headers=cash_h).status_code == 403
    assert client.get("/api/ml/overview", headers=cash_h).status_code == 403
    assert "cost_price" not in client.get("/api/products?page_size=5", headers=cash_h).json()["items"][0]

    target = next(p for p in client.get("/api/products?in_stock_only=true&page_size=20", headers=adm_h).json()["items"] if p["current_stock"] >= 15)
    before = target["current_stock"]
    assert client.post("/api/invoices", headers=adm_h, json={"items": [{"product_id": target["id"], "quantity": before + 5}]}).status_code == 400
    assert client.get(f"/api/products/{target['id']}", headers=adm_h).json()["current_stock"] == before

    hdr = {**adm_h, "Idempotency-Key": "idem-001"}
    body = {"payment_mode": "card", "region": "East", "segment": "Corporate", "items": [{"product_id": target["id"], "quantity": 12}]}
    r1 = client.post("/api/invoices", headers=hdr, json=body)
    r2 = client.post("/api/invoices", headers=hdr, json=body)
    assert r1.status_code == 201 and r1.json()["id"] == r2.json()["id"]
    assert client.get(f"/api/products/{target['id']}", headers=adm_h).json()["current_stock"] == before - 12
    assert client.get(f"/api/invoices/{r1.json()['id']}/receipt", headers=adm_h).content[:4] == b"%PDF"
