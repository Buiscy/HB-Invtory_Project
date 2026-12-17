#!/usr/bin/python3
"""Initialise the database: tables, branches, sample stock, admin user.

Safe to re-run. The admin password comes from $ADMIN_PASSWORD, or
--generate-password (printed once), or a prompt. Only its hash is stored.

  python3 setup.py [--generate-password] [--demo-users] [--reset-admin-password]
"""
import argparse
import getpass
import os
import random
import secrets
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session

load_dotenv()

from admin import get_user, hash_password  # noqa: E402
from api_funcs import create_prod_id_list, sync_products  # noqa: E402
from models import Base, Branch, User  # noqa: E402

BRANCHES = ["holb", "stone"]
ADMIN_NAME = os.environ.get("ADMIN_USERNAME", "admin")
SAMPLE_PRODUCTS = 10  # used if the product API is unreachable
MIN_PASSWORD_LEN = 8


def create_database(url):
    if url.get_backend_name() in ("mysql", "mariadb"):
        # URL.set(database=None) would keep the old name, so rebuild the URL
        server_url = URL.create(url.drivername, url.username, url.password,
                                url.host, url.port, None, url.query)
        engine = create_engine(server_url)
        with engine.connect() as conn:
            conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{
                        url.database}`"))
        engine.dispose()


def get_admin_password(generate):
    password = os.environ.get("ADMIN_PASSWORD")
    if not password and generate:
        return secrets.token_urlsafe(16), True
    if not password and sys.stdin.isatty():
        password = getpass.getpass("Admin password: ")
        if password != getpass.getpass("Confirm: "):
            sys.exit("Passwords do not match.")
    if not password:
        sys.exit("Set ADMIN_PASSWORD, use --generate-password, or run in a terminal.")
    if len(password) < MIN_PASSWORD_LEN:
        sys.exit(f"Password must be at least {MIN_PASSWORD_LEN} characters.")
    return password, False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate-password", action="store_true")
    ap.add_argument("--reset-admin-password", action="store_true")
    ap.add_argument("--demo-users", action="store_true",
                    help="also create one common user per branch")
    args = ap.parse_args()

    if "DATABASE_URL" not in os.environ:
        sys.exit("DATABASE_URL is not set (see .env).")
    url = make_url(os.environ["DATABASE_URL"])
    create_database(url)
    engine = create_engine(url, pool_pre_ping=True)
    Base.metadata.create_all(engine)

    shown = []  # generated credentials, printed once at the end
    with Session(engine) as session:  # single transaction
        # branches
        for name in BRANCHES:
            if not session.scalar(select(Branch).where(Branch.name == name)):
                session.add(Branch(name=name))
        session.flush()

        # sample stock
        prod_ids = sorted(create_prod_id_list())
        if not prod_ids:
            print(f"Product API unreachable: using sample ids 1-{SAMPLE_PRODUCTS}. "
                  "Re-run setup later to add the real products.")
            prod_ids = list(range(1, SAMPLE_PRODUCTS + 1))
        rng = random.Random(42)
        added = sync_products(session, prod_ids, lambda: rng.randint(0, 100))
        print(f"Added {added} stock rows")

        # admin
        admin = get_user(session, ADMIN_NAME)
        if admin and not args.reset_admin_password:
            print(f"Admin '{ADMIN_NAME}' already exists, unchanged")
        else:
            password, generated = get_admin_password(args.generate_password)
            if admin:
                admin.password_hash = hash_password(password)
            else:
                session.add(User(name=ADMIN_NAME, role="admin",
                                 password_hash=hash_password(password)))
            if generated:
                shown.append((ADMIN_NAME, password))

        # demo users
        if args.demo_users:
            for branch in session.scalars(select(Branch)):
                name = f"{branch.name}_user"
                if not get_user(session, name):
                    password = secrets.token_urlsafe(12)
                    session.add(User(name=name, role="common",
                                     branch_id=branch.id,
                                     password_hash=hash_password(password)))
                    shown.append((name, password))

        session.commit()
    engine.dispose()

    if shown:
        print("\nGenerated credentials (shown once, not stored):")
        for name, password in shown:
            print(f"  {name}: {password}")
    print("Setup complete.")


if __name__ == "__main__":
    main()
