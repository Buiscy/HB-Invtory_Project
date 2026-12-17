import os
import datetime as dt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from database import get_session
from admin import get_user
from dotenv import load_dotenv
load_dotenv()

SECRET = os.environ["JWT_SECRET"]
oauth2 = OAuth2PasswordBearer(tokenUrl="auth/login")


def make_token(user):
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)
    return jwt.encode({"sub": user.name, "exp": exp},
                      SECRET, algorithm="HS256")


def current_user(token=Depends(oauth2), session=Depends(get_session)):
    try:
        name = jwt.decode(token, SECRET, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")
    user = get_user(session, name)
    if not user or user.status != "active":
        raise HTTPException(401, "Invalid user")
    return user


def admin_only(user=Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Admin only")
    return user
