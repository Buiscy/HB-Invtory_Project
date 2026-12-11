#!/usr/bin/python3
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, select
from models import Base, Branch, Product
from api_funcs import create_prod_id_list


def print_all_stock(session):
    print("---Branches---")
    for branch in session.scalars(select(Branch)):
        print(f"   {branch.id}: {branch.name}\n---Products---")
        products_by_id = create_prod_id_list()
        for item in session.scalars(select(Product)):
            prod_name = products_by_id.get(item.prod_id, "")
            print(
                f"      ID: {
                    item.id} Name: {prod_name} Stock: {
                    item.stock} Branch: {
                    branch.name}")


def change_stock(session, branch, id, new_val):
    item = session.scalar(
        select(Product).where(
            Product.branch_id == branch,
            Product.id == id))
    if not item:
        print("Invalid item")
    else:
        item.stock = new_val
        products_by_id = create_prod_id_list()
        prod_name = products_by_id.get(item.prod_id, "")
        print(item.id, prod_name, "stock set to", item.stock)
        session.commit()


if __name__ == "__main__":
    active_branch = 8
    db_engine = create_engine(
        'mysql+mysqldb://holb:root@localhost:3306/hbntory')
    Base.metadata.create_all(db_engine)

    session = Session(db_engine)
    change_stock(session, active_branch, 351, 15)
