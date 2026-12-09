#!/usr/bin/python3
from sqlalchemy import create_engine, text
import sys
from models import Base, User, Branch, Product
engine = create_engine(
    f'mysql+mysqldb://{sys.argv[1]}:{sys.argv[2]}@localhost:3306')
with engine.connect() as conn:
    conn.execute(text("CREATE DATABASE IF NOT EXISTS hbntory"))
    conn.commit()

db_engine = create_engine(
    f'mysql+mysqldb://{sys.argv[1]}:{sys.argv[2]}@localhost:3306/hbntory')
Base.metadata.create_all(db_engine)
