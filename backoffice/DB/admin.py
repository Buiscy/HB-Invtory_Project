from sqlalchemy import select
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from models import User


ph = PasswordHasher()


_DUMMY_HASH = ph.hash("dummy-password-for-timing")


def hash_password(password):
    return ph.hash(password)


def check_password(user, password: str) -> bool:
    try:
        ph.verify(user.password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False
    if ph.check_needs_rehash(user.password_hash):
        user.password_hash = ph.hash(password)
    return True


def authenticate(session, name, password):
    user = get_user(session, name)
    if user is None:
        try:
            ph.verify(_DUMMY_HASH, password)
        except VerifyMismatchError:
            pass
        return None
    if not check_password(user, password) or user.status != "active":
        return None
    return user


def get_user(session, name):
    return session.scalar(select(User).where(User.name == name))
