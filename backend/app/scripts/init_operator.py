#!/usr/bin/env python3
"""Safe operator account initialization script for production deployments."""

from __future__ import annotations

import getpass
import os
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import get_session_factory
from app.models import User, UserPreference


def main() -> None:
    email = (os.getenv("OPERATOR_EMAIL") or input("Operator email: ")).strip().lower()
    if not email or "@" not in email:
        raise SystemExit("A valid operator email address is required.")
    display_name = (os.getenv("OPERATOR_NAME") or "DubLoop Operator").strip()
    password = os.getenv("OPERATOR_PASSWORD") or getpass.getpass("Operator password (min 12 chars): ")
    if len(password) < 12:
        raise SystemExit("Refusing weak password: minimum 12 characters required.")

    db = get_session_factory()()
    try:
        existing = db.scalar(select(User).where(User.email == email))
        if existing:
            existing.role = "operator"
            existing.password_hash = hash_password(password)
            existing.is_active = True
            db.commit()
            print(f"Updated existing operator account: {email}")
            return
        user = User(
            email=email,
            display_name=display_name,
            password_hash=hash_password(password),
            role="operator",
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(UserPreference(user_id=user.id, preferred_categories=["science", "technology"]))
        db.commit()
        print(f"Created operator account: {email}")
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
