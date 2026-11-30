
import os
import hashlib
import hmac
import secrets
from functools import lru_cache

from datetime import datetime, timezone
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Text
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

# Database configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "connecttel.db")

from dotenv import load_dotenv

load_dotenv(os.path.join(BASE_DIR, "..", ".env"))


def _resolve_database_url(database_url, is_render, db_path):
    if not is_render:
        return database_url or f"sqlite:///{db_path}"

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL must be set on Render."
        )

    try:
        parsed_url = make_url(database_url)
    except ArgumentError:
        raise RuntimeError(
            "DATABASE_URL must be a valid SQLAlchemy URL."
        ) from None

    if parsed_url.drivername.startswith("sqlite"):
        raise RuntimeError(
            "SQLite is not supported on Render; configure PostgreSQL."
        )

    if parsed_url.drivername != "postgresql+psycopg":
        raise RuntimeError(
            "Render DATABASE_URL must use the SQLAlchemy Psycopg 3 driver."
        )

    if parsed_url.query.get("sslmode") not in (
        "require",
        "verify-ca",
        "verify-full",
    ):
        raise RuntimeError(
            "Render DATABASE_URL must enable SSL with sslmode=require or stricter."
        )

    return database_url


IS_RENDER = os.getenv("RENDER", "").strip().lower() == "true"
DATABASE_URL = _resolve_database_url(
    os.getenv("DATABASE_URL"),
    IS_RENDER,
    DB_PATH,
)

engine_kwargs = {"pool_pre_ping": True}

if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(
    DATABASE_URL,
    **engine_kwargs
)
print(f"DB CHECK: RENDER={IS_RENDER}, DRIVER={engine.url.drivername}")

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
# User accounts
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    reset_token_hash = Column(String(255), nullable=True)
    reset_token_expires_at = Column(DateTime, nullable=True)

    predictions = relationship(
        "Prediction",
        back_populates="user",
        cascade="all, delete-orphan"
    )


# Prediction history
class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    churn_prediction = Column(Integer, nullable=False)
    churn_result = Column(String(20), nullable=False)
    churn_probability = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False)

    customer_data = Column(Text, nullable=False)

    user = relationship("User", back_populates="predictions")


# Create database tables
@lru_cache(maxsize=1)
def init_db():
    Base.metadata.create_all(bind=engine)


# Secure password hashing using PBKDF2
def hash_password(password):
    salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    return f"{salt.hex()}${password_hash.hex()}"


def verify_password(password, stored_hash):
    try:
        salt_hex, hash_hex = stored_hash.split("$")

        salt = bytes.fromhex(salt_hex)

        calculated_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            600000
        )

        return hmac.compare_digest(
            calculated_hash.hex(),
            hash_hex
        )

    except (ValueError, TypeError):
        return False
