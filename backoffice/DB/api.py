import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import engine, get_session
from auth import current_user, admin_only, make_token
from admin import authenticate, get_user, hash_password
from api_funcs import create_prod_id_list, sync_products
from models import Branch, StockItem, User

log = logging.getLogger("hbntory")


@asynccontextmanager
async def lifespan(app):
    try:
        with Session(engine) as session:
            log.info(
                "Product sync: %d stock rows added",
                sync_products(session))
    except Exception as exc:
        log.warning("Product sync skipped: %s", exc)
    yield


app = FastAPI(title="hbntory", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000",
                   "http://127.0.0.1:3000"
                   ],  # front end's origin
    allow_methods=["*"],
    allow_headers=["*"],
)


# schemas
class StockOut(BaseModel):
    id: int
    prod_id: int
    name: str
    stock: int
    branch_id: int


class StockSet(BaseModel):
    stock: int = Field(ge=0)


class StockAdjust(BaseModel):
    delta: int


class UserCreate(BaseModel):
    name: str
    password: str = Field(min_length=8)
    role: Literal["admin", "common"] = "common"
    branch_id: int | None = None


class UserUpdate(BaseModel):
    status: Literal["active", "inactive"] | None = None
    role: Literal["admin", "common"] | None = None
    branch_id: int | None = None
    password: str | None = Field(default=None, min_length=8)


# helpers
def check_branch_access(user, branch_id):
    if user.role != "admin" and user.branch_id != branch_id:
        raise HTTPException(403, "Not your branch")


def to_out(item, names):
    return StockOut(id=item.id, prod_id=item.prod_id, stock=item.stock,
                    branch_id=item.branch_id,
                    name=names.get(item.prod_id, "(removed from catalog)"))


def get_item_or_404(session, item_id):
    item = session.get(StockItem, item_id)
    if not item:
        raise HTTPException(404, "Item not found")
    return item


def user_out(user):
    return {"id": user.id, "name": user.name, "role": user.role,
            "status": user.status, "branch_id": user.branch_id}


def check_role_branch(session, role, branch_id):
    if role == "common" and branch_id is None:
        raise HTTPException(422, "common users need a branch_id")
    if role == "admin" and branch_id is not None:
        raise HTTPException(422, "admins must not have a branch_id")
    if branch_id is not None and not session.get(Branch, branch_id):
        raise HTTPException(422, "branch does not exist")


# auth
@app.post("/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(),
          session=Depends(get_session)):
    user = authenticate(session, form.username, form.password)
    if not user:
        raise HTTPException(401, "Invalid username or password")
    session.commit()
    return {"access_token": make_token(user), "token_type": "bearer"}


@app.get("/me")
def me(user=Depends(current_user)):
    return {
        "id": user.id,
        "name": user.name,
        "role": user.role,
        "branch_id": user.branch_id}


# branches & stock
@app.get("/branches")
def list_branches(user=Depends(current_user), session=Depends(get_session)):
    stmt = select(Branch)
    if user.role != "admin":
        stmt = stmt.where(Branch.id == user.branch_id)
    return [{"id": b.id, "name": b.name} for b in session.scalars(stmt)]


@app.get("/branches/{branch_id}/stock", response_model=list[StockOut])
def branch_stock(branch_id: int, user=Depends(current_user),
                 session=Depends(get_session)):
    check_branch_access(user, branch_id)
    if not session.get(Branch, branch_id):
        raise HTTPException(404, "Branch not found")
    names = create_prod_id_list()
    items = session.scalars(
        select(StockItem).where(StockItem.branch_id == branch_id))
    return [to_out(i, names) for i in items]


@app.get("/products/{prod_id}/stock", response_model=list[StockOut])
def product_across_branches(
        prod_id: int,
        _=Depends(admin_only),
        session=Depends(get_session)):
    names = create_prod_id_list()
    items = session.scalars(
        select(StockItem).where(
            StockItem.prod_id == prod_id))
    return [to_out(i, names) for i in items]


@app.put("/stock/{item_id}", response_model=StockOut)
def set_stock(item_id: int, body: StockSet, user=Depends(current_user),
              session=Depends(get_session)):
    item = get_item_or_404(session, item_id)
    check_branch_access(user, item.branch_id)
    item.stock = body.stock
    session.commit()
    return to_out(item, create_prod_id_list())


@app.post("/stock/{item_id}/adjust", response_model=StockOut)
def adjust_stock(item_id: int, body: StockAdjust, user=Depends(current_user),
                 session=Depends(get_session)):
    item = get_item_or_404(session, item_id)
    check_branch_access(user, item.branch_id)
    if item.stock + body.delta < 0:
        raise HTTPException(400, "Stock can't go below zero")
    item.stock += body.delta
    session.commit()
    return to_out(item, create_prod_id_list())


# users (admin)
@app.post("/users", status_code=201)
def create_user(body: UserCreate, _=Depends(admin_only),
                session=Depends(get_session)):
    check_role_branch(session, body.role, body.branch_id)
    if get_user(session, body.name):
        raise HTTPException(409, "User already exists")
    user = User(name=body.name, password_hash=hash_password(body.password),
                role=body.role, branch_id=body.branch_id)
    session.add(user)
    session.commit()
    return {"id": user.id, "name": user.name}


@app.get("/users")
def list_users(_=Depends(admin_only), session=Depends(get_session)):
    return [
        user_out(u) for u in session.scalars(
            select(User).order_by(
                User.id))]


@app.patch("/users/{user_id}")
def update_user(user_id: int, body: UserUpdate, admin=Depends(admin_only),
                session=Depends(get_session)):
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items()
               if v is not None or k == "branch_id"}
    if not changes:
        raise HTTPException(422, "Nothing to update")
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    if user.id == admin.id and (changes.get("status") == "inactive"
                                or changes.get("role") == "common"):
        raise HTTPException(
            400, "You can't deactivate or demote your own account")
    if "role" in changes or "branch_id" in changes:
        check_role_branch(session, changes.get("role", user.role),
                          changes.get("branch_id", user.branch_id))
    for field, value in changes.items():
        if field == "password":
            user.password_hash = hash_password(value)
        else:
            setattr(user, field, value)
    session.commit()
    return user_out(user)
