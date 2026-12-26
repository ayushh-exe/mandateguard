from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

from app.decision import decide

NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)


def mandate(**overrides):
    values = dict(
        status="ACTIVE",
        expires_at=NOW + timedelta(days=1),
        allowed_merchants=["nike.com"],
        max_amount_per_txn=Decimal("4000.00"),
        max_total=Decimal("10000.00"),
        spent_total=Decimal("0.00"),
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def test_approved():
    assert decide(mandate(), "nike.com", Decimal("1000.00"), NOW) == ("APPROVED", None)


def test_revoked():
    assert decide(mandate(status="REVOKED"), "nike.com", Decimal("1"), NOW) == ("DECLINED", "MANDATE_REVOKED")


def test_expired():
    expired = mandate(expires_at=NOW - timedelta(seconds=1))
    assert decide(expired, "nike.com", Decimal("1"), NOW) == ("DECLINED", "MANDATE_EXPIRED")


def test_wrong_merchant():
    assert decide(mandate(), "adidas.com", Decimal("1"), NOW) == ("DECLINED", "MERCHANT_NOT_ALLOWED")


def test_over_per_transaction_limit():
    assert decide(mandate(), "nike.com", Decimal("4000.01"), NOW) == ("DECLINED", "EXCEEDS_PER_TXN_LIMIT")


def test_over_total_budget():
    nearly_spent = mandate(spent_total=Decimal("9000.00"))
    assert decide(nearly_spent, "nike.com", Decimal("1500.00"), NOW) == ("DECLINED", "EXCEEDS_TOTAL_BUDGET")


def test_exactly_at_limits_is_allowed():
    at_edge = mandate(spent_total=Decimal("6000.00"))
    assert decide(at_edge, "nike.com", Decimal("4000.00"), NOW) == ("APPROVED", None)
