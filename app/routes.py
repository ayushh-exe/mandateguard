import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.decision import decide
from app.models import Agent, Mandate, Payment, Token
from app.schemas import MandateCreate, MandateOut, PaymentCreate, PaymentOut

router = APIRouter()


@router.post("/mandates", response_model=MandateOut, status_code=201)
def create_mandate(body: MandateCreate, db: Session = Depends(get_db)):
    agent = db.get(Agent, body.agent_id)
    token = db.get(Token, body.token_id)
    if agent is None or token is None:
        raise HTTPException(status_code=404, detail="agent or token not found")
    if agent.status != "ACTIVE":
        raise HTTPException(status_code=422, detail="agent is not active")
    if agent.user_id != token.user_id:
        raise HTTPException(status_code=422, detail="agent and token belong to different users")

    mandate = Mandate(**body.model_dump())
    db.add(mandate)
    db.commit()
    db.refresh(mandate)
    return mandate


@router.get("/mandates/{mandate_id}", response_model=MandateOut)
def get_mandate(mandate_id: uuid.UUID, db: Session = Depends(get_db)):
    mandate = db.get(Mandate, mandate_id)
    if mandate is None:
        raise HTTPException(status_code=404, detail="mandate not found")
    return mandate


def _replay(existing: Payment, body: PaymentCreate, response: Response) -> Payment:
    same_request = (
        existing.mandate_id == body.mandate_id
        and existing.merchant == body.merchant
        and existing.amount == body.amount
    )
    if not same_request:
        raise HTTPException(
            status_code=422,
            detail="Idempotency-Key was already used with a different request",
        )
    response.status_code = 200
    response.headers["Idempotent-Replayed"] = "true"
    return existing


@router.post("/payments", response_model=PaymentOut, status_code=201)
def create_payment(
    body: PaymentCreate,
    response: Response,
    idempotency_key: Annotated[str, Header(min_length=1, max_length=128)],
    db: Session = Depends(get_db),
):
    existing = db.scalar(select(Payment).where(Payment.idempotency_key == idempotency_key))
    if existing is not None:
        return _replay(existing, body, response)

    mandate = db.get(Mandate, body.mandate_id)
    if mandate is None:
        raise HTTPException(status_code=404, detail="mandate not found")

    decision, reason = decide(mandate, body.merchant, body.amount, datetime.now(timezone.utc))
    if decision == "APPROVED":
        mandate.spent_total = mandate.spent_total + body.amount

    payment = Payment(
        idempotency_key=idempotency_key,
        mandate_id=mandate.id,
        merchant=body.merchant,
        amount=body.amount,
        decision=decision,
        reason=reason,
    )
    db.add(payment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(Payment).where(Payment.idempotency_key == idempotency_key))
        if existing is not None:
            return _replay(existing, body, response)
        raise

    db.refresh(payment)
    return payment
