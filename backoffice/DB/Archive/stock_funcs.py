#!/usr/bin/python3
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, select
from models import Base, Branch, StockItem
from backoffice.DB.api_funcs import create_prod_id_list


def print_all_stock(session):
    print("---Branches---")
    for branch in session.scalars(select(Branch)):
        print(f"   {branch.id}: {branch.name}\n---Products---")
        products_by_id = create_prod_id_list()
        for item in session.scalars(select(StockItem)):
            prod_name = products_by_id.get(item.prod_id, "")
            print(
                f"      ID: {
                    item.id} Name: {prod_name} Stock: {
                    item.stock} Branch: {
                    branch.name}")


def change_stock(session, branch, id, new_val):
    item = get_item(session, branch, id)
    if not item:
        print("Invalid item")
    else:
        item.stock = new_val
        products_by_id = create_prod_id_list()
        prod_name = products_by_id.get(item.prod_id, "")
        print(item.id, prod_name, "stock set to", item.stock)
        session.commit()


def get_product_stock_across_branches(session, id):
    item = session.scalar(
        select(StockItem).where(
            StockItem.prod_id == id)).all()
    if not item:
        print("Invalid item")
    else:
        return item


def get_branch_stock(session, branch):
    stmt = select(StockItem)
    if branch:
        stmt = stmt.where(StockItem.branch_id == branch)
    item = session.scalars(stmt)
    if not item:
        print("Invalid item")
    else:
        return item


def get_item(session, branch, id):
    stmt = select(StockItem)
    if id:
        stmt = stmt.where(StockItem.prod_id == id)
    if branch:
        stmt = stmt.where(StockItem.branch_id == branch)
    item = session.scalar(stmt)
    if not item:
        print("Invalid item")
    else:
        return item


if __name__ == "__main__":
    active_branch = 1
    db_engine = create_engine(
        'mysql+mysqldb://holb:root@localhost:3306/hbntory')
    Base.metadata.create_all(db_engine)

    session = Session(db_engine)
    print_all_stock(session)
