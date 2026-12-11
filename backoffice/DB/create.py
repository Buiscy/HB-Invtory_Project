#!/usr/bin/python3
from sqlalchemy import select, text
from models import Branch, Product, User
from api_funcs import get_products_json
from admin import hash_password


def create_branch(session, name):
    new_branch = session.scalar(select(Branch).where(Branch.name == name))
    if not new_branch:
        new_branch = Branch(name=name)
        session.add(new_branch)
        session.commit()

    for item in get_products_json():
        new_prod = session.scalar(
            select(Product).where(
                Product.prod_id == item["id"],
                Product.branch_id == new_branch.id))
        if not new_prod:
            new_prod = Product(prod_id=item["id"], branch_id=new_branch.id)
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
