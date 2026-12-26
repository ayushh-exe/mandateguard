from datetime import datetime
from decimal import Decimal


def decide(mandate, merchant: str, amount: Decimal, now: datetime) -> tuple[str, str | None]:
    """Return (decision, reason). Pure function: no database, no side effects."""
    if mandate.status != "ACTIVE":
        return "DECLINED", "MANDATE_REVOKED"
    if mandate.expires_at <= now:
        return "DECLINED", "MANDATE_EXPIRED"
    if merchant not in mandate.allowed_merchants:
        return "DECLINED", "MERCHANT_NOT_ALLOWED"
    if amount > mandate.max_amount_per_txn:
        return "DECLINED", "EXCEEDS_PER_TXN_LIMIT"
    if mandate.spent_total + amount > mandate.max_total:
        return "DECLINED", "EXCEEDS_TOTAL_BUDGET"
    return "APPROVED", None
