#!/usr/bin/python3
"""create models for db"""

from sqlalchemy import CheckConstraint, Column, Integer
from sqlalchemy import String, ForeignKey, UniqueConstraint
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    """User for mysql db"""

    __tablename__ = "users"
    id = Column(
        Integer,
        autoincrement=True,
        unique=True,
        primary_key=True,
        nullable=False)
    name = Column(String(128), unique=True, nullable=False)
    branch_id = Column(Integer, ForeignKey('branches.id'))
    password_hash = Column(String(255), nullable=False)
    status = Column(String(20), default='active', nullable=False)
    role = Column(String(20), default='common', nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'inactive')",
            name="check_user_status"),
        CheckConstraint("role IN ('admin', 'common')", name="check_user_role"),
    )


class Branch(Base):
    """Branch for mysql db"""

    __tablename__ = "branches"
    id = Column(
        Integer,
        autoincrement=True,
        unique=True,
        primary_key=True,
        nullable=False)
    name = Column(String(128), unique=True, nullable=False)


class StockItem(Base):
    """Stock for mysql db"""

    __tablename__ = "stock"
    id = Column(
        Integer,
        autoincrement=True,
        unique=True,
        primary_key=True,
        nullable=False)
    prod_id = Column(
        Integer,
        nullable=False)
    stock = Column(Integer, nullable=False, default=0)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=False)

    __table_args__ = (
        UniqueConstraint('prod_id', 'branch_id', name='uq_prod'),
        CheckConstraint("stock >= 0", name="ck_stock_nonneg")
    )
