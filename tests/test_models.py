import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Agent, Mandate, Payment, Token, User


@pytest.fixture
def db():
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    yield session
    session.close()
    if transaction.is_active:
        transaction.rollback()
    connection.close()


def make_mandate(db, **overrides):
    user = User(email=f"{uuid.uuid4()}@example.com")
    db.add(user)
    db.flush()
    agent = Agent(user_id=user.id, name="shopper", public_key="test-key")
    token = Token(user_id=user.id, token_ref=uuid.uuid4().hex, last4="4242")
    db.add_all([agent, token])
    db.flush()
    values = dict(
        agent_id=agent.id,
        token_id=token.id,
        max_amount_per_txn=Decimal("4000.00"),
        max_total=Decimal("10000.00"),
        allowed_merchants=["nike.com"],
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    values.update(overrides)
    mandate = Mandate(**values)
    db.add(mandate)
    db.flush()
    return mandate


def test_mandate_defaults_and_exact_money(db):
    mandate = make_mandate(db)
    db.refresh(mandate)
    assert mandate.status == "ACTIVE"
    assert mandate.spent_total == Decimal("0.00")
    assert mandate.max_total == Decimal("10000.00")


def test_database_refuses_overspent_mandate(db):
    with pytest.raises(IntegrityError):
        make_mandate(db, spent_total=Decimal("10000.01"))


def test_database_refuses_negative_limit(db):
    with pytest.raises(IntegrityError):
        make_mandate(db, max_amount_per_txn=Decimal("-5.00"))


def test_duplicate_idempotency_key_refused(db):
    mandate = make_mandate(db)
    db.add(Payment(idempotency_key="abc", mandate_id=mandate.id, merchant="nike.com",
                   amount=Decimal("100.00"), decision="APPROVED"))
    db.flush()
    db.add(Payment(idempotency_key="abc", mandate_id=mandate.id, merchant="nike.com",
                   amount=Decimal("100.00"), decision="APPROVED"))
    with pytest.raises(IntegrityError):
        db.flush()
