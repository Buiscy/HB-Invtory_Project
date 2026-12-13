from sqlalchemy import select
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from models import User
ph = PasswordHasher()


def hash_password(password):
    hashed_pswd = ph.hash(password)
    return hashed_pswd


def check_password(user, password: str) -> bool:
    try:
        ph.verify(user.password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False
    if ph.check_needs_rehash(user.password_hash):
        user.password_hash = ph.hash(password)
    return True


def login(session):
    while True:
        username = input("Username: ")
        password = input("password: ")
        user = get_user(session, username)
        if not user:
            print("Invalid username or password")
        elif check_password(user, password):
            if user.status == 'active':
                return user
            else:
                print("User is deactivated")
        else:
            print("Invalid username or password")


def get_user(session, name):
    return session.scalar(select(User).where(User.name == name))
