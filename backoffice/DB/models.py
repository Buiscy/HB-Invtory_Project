#!/usr/bin/python3
"""create models for db"""

from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint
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
    username = Column(String(128), unique=True, nullable=False)
    branch_id = Column(Integer, ForeignKey('branches.id'), nullable=False)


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


class Product(Base):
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
    )
