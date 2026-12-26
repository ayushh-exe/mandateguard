import uuid

from app.db import SessionLocal
from app.models import Agent, Token, User


def main() -> None:
    with SessionLocal() as db:
        user = User(email=f"demo-{uuid.uuid4().hex[:8]}@example.com")
        db.add(user)
        db.flush()
        agent = Agent(user_id=user.id, name="demo-shopper", public_key="placeholder-until-day-9")
        token = Token(user_id=user.id, token_ref=uuid.uuid4().hex, last4="4242")
        db.add_all([agent, token])
        db.commit()
        print(f"AGENT_ID={agent.id}")
        print(f"TOKEN_ID={token.id}")


if __name__ == "__main__":
    main()
