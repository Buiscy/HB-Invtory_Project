#!/usr/bin/python3
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
import sys
from models import Base
from create import create_branch, create_db, populate_db
from stock_funcs import print_all_stock
from admin import login


if __name__ == "__main__":
    db_engine = create_engine(
        f'mysql+mysqldb://{sys.argv[1]}:{sys.argv[2]}@localhost:3306/hbntory')
    try:
        Base.metadata.create_all(db_engine)
    except OperationalError:
        print("Creating DB and populating")
        create_db_engine = create_engine(
            f'mysql+mysqldb://{sys.argv[1]}:{sys.argv[2]}@localhost:3306')
        create_db(create_db_engine)

        db_engine = create_engine(
            f'mysql+mysqldb://{sys.argv[1]}:{sys.argv[2]}@localhost:3306/hbntory')
        Base.metadata.create_all(db_engine)
        session = Session(db_engine)
        populate_db(session)

    session = Session(db_engine)
    create_branch(session, 'holb')
    print_all_stock(session)

    user = login(session)
    print(f"logged in as {user.name} Role: {user.role}")
    active_branch = user.branch_id
