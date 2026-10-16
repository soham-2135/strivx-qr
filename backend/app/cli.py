import argparse
import getpass
import json
import os
import uuid

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Audit, Category, DefaultTopic, User
from app.schemas import UserInput
from app.security import lock_accounts, password_hasher

CATEGORIES = [
    (
        "cafes",
        "Cafes and restaurants",
        ["food quality", "taste", "staff", "ambience", "cleanliness", "service"],
    ),
    (
        "salons",
        "Salons and barbershops",
        ["styling", "staff", "service", "hygiene", "overall experience"],
    ),
    (
        "retail",
        "Retail stores and local shops",
        ["product quality", "variety", "staff assistance", "pricing", "shopping experience"],
    ),
    (
        "gyms",
        "Gyms and fitness studios",
        ["equipment", "trainers", "cleanliness", "facilities", "atmosphere"],
    ),
    (
        "hotels",
        "Hotels and hospitality",
        ["staff", "room comfort", "cleanliness", "facilities", "guest experience"],
    ),
]


def seed_categories(session: Session) -> None:
    for key, label, topics in CATEGORIES:
        if session.scalar(select(Category).where(Category.key == key)):
            continue
        category = Category(id=uuid.uuid4(), key=key, label=label)
        session.add(category)
        session.flush()
        session.add_all(
            DefaultTopic(category_id=category.id, label=topic, position=position)
            for position, topic in enumerate(topics)
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="StrivX operator CLI")
    parser.add_argument("command", choices=["seed-categories", "create-admin", "cleanup"])
    args = parser.parse_args()
    with Session(engine()) as session, session.begin():
        if args.command == "seed-categories":
            seed_categories(session)
            print("Category defaults ready; no businesses or usage data seeded.")
        elif args.command == "cleanup":
            from app.cleanup import cleanup

            print(json.dumps(cleanup(session)))
        else:
            lock_accounts(session)
            email = os.environ.get("ADMIN_EMAIL") or input("Admin email: ")
            password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass(
                "Password (12+ characters): "
            )
            try:
                payload = UserInput(
                    email=email.strip().lower(), password=password, role="super_admin"
                )
            except ValidationError:
                raise SystemExit(
                    "Invalid email/password. Use 12–128 characters and avoid common passwords."
                ) from None
            if session.scalar(select(User).where(User.email == payload.email.lower())):
                raise SystemExit("Account already exists.")
            user = User(
                email=payload.email.lower(),
                password_hash=password_hasher.hash(payload.password),
                role="super_admin",
            )
            session.add(user)
            session.flush()
            session.add(
                Audit(
                    actor_id=user.id,
                    action="user.bootstrap",
                    entity_type="user",
                    entity_id=user.id,
                    changes={},
                )
            )
            print("Admin created. TOTP enrollment is required at first login.")


if __name__ == "__main__":
    main()
