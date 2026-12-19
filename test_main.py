from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_cross_border_transfer():
    payload = {
        "sender_currency": "ETB",
        "receiver_currency": "KES",
        "amount": 5000,
        "merchant_reference": "TEST-ORDER-01"
    }
    response = client.post("/api/v1/transfer", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["brand"] == "Wahid (ዋሕድ)"
    assert data["delivered_amount"] == "5145.0 KES"


def test_get_transactions():
    response = client.get("/api/v1/transactions")
    assert response.status_code == 200
    assert "records" in response.json()
