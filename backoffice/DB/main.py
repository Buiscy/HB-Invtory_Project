#!/usr/bin/python3
from sqlalchemy.orm import Session
import sys
from sqlalchemy import create_engine, select
from models import Base, Branch, Product
from api_funcs import get_products_json
from create_branch import create_branch


if __name__ == "__main__":
    db_engine = create_engine(
        f'mysql+mysqldb://{sys.argv[1]}:{sys.argv[2]}@localhost:3306/hbntory')
    Base.metadata.create_all(db_engine)

    session = Session(db_engine)
    create_branch(session, "stone")
    print("---Branches---")
    for branch in session.scalars(select(Branch)):
        print(f"   {branch.id}: {branch.name}\n---Products---")
        products_by_id = {prod["id"]: prod["name"]
                          for prod in get_products_json()}
        for item in session.scalars(select(Product)):
            prod_name = products_by_id.get(item.prod_id, "")
            print(
                f"      ID: {
                    item.id} Name: {prod_name} Stock: {
                    item.stock} Branch: {
                    branch.name}")
