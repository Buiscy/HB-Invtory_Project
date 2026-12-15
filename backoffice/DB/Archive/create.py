#!/usr/bin/python3
from sqlalchemy import select, text
from models import Branch, StockItem, User
from product_mcp_server.server.server import list_products
from admin import hash_password


def create_branch(session, name):
    new_branch = session.scalar(select(Branch).where(Branch.name == name))
    if not new_branch:
        new_branch = Branch(name=name)
        session.add(new_branch)

    for item in list_products()["products"]:
        new_prod = session.scalar(
            select(StockItem).where(
                StockItem.prod_id == item["id"],
                StockItem.branch_id == new_branch.id))
        if not new_prod:
            new_prod = StockItem(prod_id=item["id"], branch_id=new_branch.id)
            session.add(new_prod)
    session.commit()


def create_user(session, name, password, role='common'):
    new_user = session.scalar(select(User).where(User.name == name))
    if not new_user:
        new_user = User(
            name=name,
            password_hash=hash_password(password),
            role=role)
        session.add(new_user)
        session.commit()
    else:
        print("User already exists")


def create_db(engine):
    with engine.connect() as conn:
        conn.execute(text("CREATE DATABASE IF NOT EXISTS hbntory"))
        conn.commit()


def populate_db(session):
    create_branch(session, 'holb')
    create_branch(session, 'stone')
    create_user(session, 'admin', 'HLBpass', 'admin')
