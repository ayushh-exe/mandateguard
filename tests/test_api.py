import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.models import Agent, Token, User


def seed(db):
    user = User(email=f"{uuid.uuid4()}@example.com")
    db.add(user)
    db.flush()
    agent = Agent(user_id=user.id, name="shopper", public_key="test-key")
    token = Token(user_id=user.id, token_ref=uuid.uuid4().hex, last4="4242")
    db.add_all([agent, token])
    db.flush()
    return agent, token


def mandate_payload(agent, token, **overrides):
    payload = {
        "agent_id": str(agent.id),
        "token_id": str(token.id),
        "max_amount_per_txn": "4000.00",
        "max_total": "10000.00",
        "allowed_merchants": ["Nike.com"],
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def mandate(client, db):
    agent, token = seed(db)
    response = client.post("/mandates", json=mandate_payload(agent, token))
    assert response.status_code == 201
    return response.json()


def pay(client, mandate_id, key=None, amount="1000.00", merchant="nike.com"):
    return client.post(
        "/payments",
        headers={"Idempotency-Key": key or uuid.uuid4().hex},
        json={"mandate_id": mandate_id, "merchant": merchant, "amount": amount},
    )


def test_create_mandate(mandate):
    assert mandate["status"] == "ACTIVE"
    assert mandate["spent_total"] == "0.00"
    assert mandate["allowed_merchants"] == ["nike.com"]


def test_mandate_rejects_agent_and_token_of_different_users(client, db):
    agent, _ = seed(db)
    _, token = seed(db)
    response = client.post("/mandates", json=mandate_payload(agent, token))
    assert response.status_code == 422


def test_mandate_rejects_total_below_per_transaction(client, db):
    agent, token = seed(db)
    response = client.post("/mandates", json=mandate_payload(agent, token, max_total="100.00"))
    assert response.status_code == 422


def test_approved_payment_updates_balance(client, mandate):
    response = pay(client, mandate["id"], amount="1000.00")
    assert response.status_code == 201
    assert response.json()["decision"] == "APPROVED"
    assert client.get(f"/mandates/{mandate['id']}").json()["spent_total"] == "1000.00"


def test_declined_payment_does_not_change_balance(client, mandate):
    response = pay(client, mandate["id"], amount="5000.00")
    assert response.status_code == 201
    assert response.json()["decision"] == "DECLINED"
    assert response.json()["reason"] == "EXCEEDS_PER_TXN_LIMIT"
    assert client.get(f"/mandates/{mandate['id']}").json()["spent_total"] == "0.00"


def test_wrong_merchant_declined(client, mandate):
    response = pay(client, mandate["id"], merchant="adidas.com")
    assert response.json()["reason"] == "MERCHANT_NOT_ALLOWED"


def test_retry_with_same_key_charges_once(client, mandate):
    first = pay(client, mandate["id"], key="order-1")
    second = pay(client, mandate["id"], key="order-1")
    assert first.status_code == 201
    assert second.status_code == 200
    assert second.headers["idempotent-replayed"] == "true"
    assert second.json()["id"] == first.json()["id"]
    assert client.get(f"/mandates/{mandate['id']}").json()["spent_total"] == "1000.00"


def test_same_key_with_different_request_is_rejected(client, mandate):
    pay(client, mandate["id"], key="order-2", amount="1000.00")
    response = pay(client, mandate["id"], key="order-2", amount="2000.00")
    assert response.status_code == 422


def test_missing_idempotency_key_is_rejected(client, mandate):
    response = client.post(
        "/payments",
        json={"mandate_id": mandate["id"], "merchant": "nike.com", "amount": "10.00"},
    )
    assert response.status_code == 422


def test_unknown_mandate_returns_404(client):
    response = pay(client, str(uuid.uuid4()))
    assert response.status_code == 404
