#!/usr/bin/python3
from sqlalchemy import select
from models import Branch, Product
from api_funcs import get_products_json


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
