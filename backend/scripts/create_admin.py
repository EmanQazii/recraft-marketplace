"""Make an account an admin (P1.5). Admin accounts are never created through the API.

Run from backend/:
    python -m scripts.create_admin admin@example.com                 promote an existing account
    python -m scripts.create_admin admin@example.com --create \\
        --full-name "ReCraft Admin" --phone 03001234567             create a new admin account
    python -m scripts.create_admin admin@example.com --revoke        remove admin rights

The password for --create is read from the ADMIN_PASSWORD environment variable, or asked for.
An admin cannot buy, sell or craft (C21), so an account that holds a seller or craftsman
profile is not promoted.
"""

import argparse
import getpass
import os
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User
from app.schemas.auth import RegisterIn
from app.services.capabilities import load_profile


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("email")
    ap.add_argument("--create", action="store_true", help="create the account if it does not exist")
    ap.add_argument("--full-name", default="ReCraft Admin")
    ap.add_argument("--phone", default="03000000000")
    ap.add_argument("--revoke", action="store_true", help="remove admin rights instead")
    args = ap.parse_args(argv)

    email = args.email.strip().lower()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if args.revoke:
            if user is None or not user.is_admin:
                print(f"{email} is not an admin.")
                return 1
            user.is_admin = False
            db.commit()
            print(f"Removed admin rights from {email}.")
            return 0

        if user is None:
            if not args.create:
                print(f"No account for {email}. Register it first, or pass --create.")
                return 1
            password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Password (min 8 characters): ")
            data = RegisterIn(email=email, password=password, full_name=args.full_name, phone=args.phone)
            user = User(email=data.email.lower(), password_hash=hash_password(data.password),
                        full_name=data.full_name, phone=data.phone, is_admin=True)
            db.add(user)
            db.commit()
            print(f"Created admin account {email} (id {user.id}).")
            return 0

        if user.is_admin:
            print(f"{email} is already an admin.")
            return 0
        held = [k for k in ("seller", "craftsman") if load_profile(db, user.id, k) is not None]
        if held:
            print(f"{email} holds a {' and '.join(held)} profile; use a separate account for admin work.")
            return 1
        user.is_admin = True
        db.commit()
        print(f"{email} is now an admin.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
