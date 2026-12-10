import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

# These tests use a real PostgreSQL database that already has schema.sql loaded.
pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="DATABASE_URL is not set",
)

client = TestClient(app)

# From the sample data in schema.sql:
# customer 1 owns recipients 1 and 2; customer 2 owns recipient 3.


def create_transfer(amount=100, customer_id=1, recipient_id=1):
    return client.post(
        "/transfers",
        json={"customerId": customer_id, "recipientId": recipient_id, "amount": amount},
    )


# ---------- GET /health ----------


def test_health_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------- POST /transfers ----------


def test_create_transfer_returns_201_with_fee_and_total():
    response = create_transfer(amount=100)
    assert response.status_code == 201
    body = response.json()
    assert body["amount"] == 100
    assert body["fee"] == 3
    assert body["total"] == 103
    assert body["status"] == "PENDING"


def test_create_transfer_uses_minimum_fee():
    body = create_transfer(amount=50).json()
    assert body["fee"] == 2
    assert body["total"] == 52


@pytest.mark.parametrize("amount", [5, 9.99, 1000.01, 5000, -10, 0])
def test_amount_outside_range_returns_400(amount):
    response = create_transfer(amount=amount)
    assert response.status_code == 400
    assert "between 10 and 1000" in response.json()["detail"]


def test_amount_that_is_not_a_number_returns_400():
    response = create_transfer(amount="abc")
    assert response.status_code == 400


def test_missing_field_returns_400():
    response = client.post("/transfers", json={"customerId": 1, "amount": 50})
    assert response.status_code == 400
    assert "recipientId" in response.json()["detail"]


def test_unknown_customer_returns_400():
    response = create_transfer(customer_id=999999)
    assert response.status_code == 400
    assert response.json()["detail"] == "Customer not found"


def test_recipient_of_another_customer_returns_400():
    # recipient 1 belongs to customer 1, not customer 2
    response = create_transfer(customer_id=2, recipient_id=1)
    assert response.status_code == 400
    assert response.json()["detail"] == "Recipient not found for this customer"


# ---------- GET /transfers/{id} ----------


def test_get_transfer_returns_it():
    created = create_transfer().json()
    response = client.get(f"/transfers/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_unknown_transfer_returns_404():
    assert client.get("/transfers/999999999").status_code == 404


# ---------- PATCH /transfers/{id}/cancel ----------


def test_cancel_pending_transfer():
    created = create_transfer().json()
    response = client.patch(f"/transfers/{created['id']}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_cancel_twice_returns_409():
    created = create_transfer().json()
    client.patch(f"/transfers/{created['id']}/cancel")
    response = client.patch(f"/transfers/{created['id']}/cancel")
    assert response.status_code == 409


def test_cancel_unknown_transfer_returns_404():
    assert client.patch("/transfers/999999999/cancel").status_code == 404


# ---------- GET /customers/{id}/transfers ----------


def test_list_customer_transfers_newest_first():
    create_transfer()
    create_transfer()
    response = client.get("/customers/1/transfers")
    assert response.status_code == 200
    dates = [t["createdAt"] for t in response.json()]
    assert len(dates) >= 2
    assert dates == sorted(dates, reverse=True)


def test_list_filters_by_status():
    created = create_transfer().json()
    client.patch(f"/transfers/{created['id']}/cancel")
    response = client.get("/customers/1/transfers?status=CANCELLED")
    assert response.status_code == 200
    statuses = {t["status"] for t in response.json()}
    assert statuses == {"CANCELLED"}


def test_list_with_invalid_status_returns_400():
    assert client.get("/customers/1/transfers?status=DONE").status_code == 400


def test_list_for_unknown_customer_returns_404():
    assert client.get("/customers/999999/transfers").status_code == 404






