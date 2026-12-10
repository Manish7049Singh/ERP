"""Provision the first ERP administrator on the configured database."""

import argparse
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.db.schema import initialize_database
from app.db.session import SessionLocal
from app.models.user import User
from app.schemas.user import UserCreate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    password = getpass("Initial password: ")
    if password != getpass("Confirm password: "):
        parser.error("Passwords do not match")
    try:
        account = UserCreate(name=args.name, email=args.email, password=password, role="admin")
    except ValidationError as exc:
        parser.error("; ".join(error["msg"] for error in exc.errors()))

    initialize_database()
    with SessionLocal() as db:
        email = account.email.lower()
        if db.query(User.id).filter(func.lower(User.email) == email).first():
            parser.error("An account already uses this email")
        db.add(User(name=account.name, email=email, password=hash_password(account.password), role="admin"))
        try:
            db.commit()
        except IntegrityError:
            parser.error("An account already uses this email")
    print(f"Administrator account created for {email}.")


if __name__ == "__main__":
    main()
