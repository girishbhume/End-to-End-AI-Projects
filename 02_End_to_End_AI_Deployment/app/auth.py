from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import User, hash_password, verify_password
from auth_config import RESET_TOKEN_EXPIRE_MINUTES

import hashlib
import hmac
import secrets

from datetime import datetime, timedelta, timezone


def register_user(db: Session, name: str, email: str, password: str):
    name = name.strip()
    email = email.strip().lower()

    if not name or not email:
        return False, "Name and email are required."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    existing_user = db.query(User).filter(User.email == email).first()

    if existing_user:
        return False, "An account with this email already exists."

    user = User(name=name, email=email, password_hash=hash_password(password))

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        return True, "Account created successfully."
    except IntegrityError:
        db.rollback()
        return False, "An account with this email already exists."
    except Exception:
        db.rollback()
        return False, "Unable to create account. Please try again."


def authenticate_user(db: Session, email: str, password: str):
    email = email.strip().lower()
    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(password, user.password_hash):
        return None

    return user


def create_password_reset_token(db: Session, email: str):
    email = email.strip().lower()
    user = db.query(User).filter(User.email == email).first()

    if not user:
        return None

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    user.reset_token_hash = token_hash
    user.reset_token_expires_at = (
        datetime.now(timezone.utc).replace(tzinfo=None)
        + timedelta(minutes=RESET_TOKEN_EXPIRE_MINUTES)
    )

    try:
        db.commit()
        return token
    except Exception:
        db.rollback()
        return None


def reset_password(db: Session, token: str, new_password: str):
    if not token or len(new_password) < 8:
        return False

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    users = db.query(User).filter(
        User.reset_token_hash.isnot(None)
    ).all()

    matched_user = None

    for user in users:
        if hmac.compare_digest(user.reset_token_hash, token_hash):
            matched_user = user
            break

    if not matched_user:
        return False

    expiry = matched_user.reset_token_expires_at

    if not expiry:
        return False

    if expiry.tzinfo is not None:
        expiry = expiry.replace(tzinfo=None)

    current_time = datetime.now(timezone.utc).replace(tzinfo=None)

    if current_time >= expiry:
        matched_user.reset_token_hash = None
        matched_user.reset_token_expires_at = None
        db.commit()
        return False

    try:
        matched_user.password_hash = hash_password(new_password)
        matched_user.reset_token_hash = None
        matched_user.reset_token_expires_at = None
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
