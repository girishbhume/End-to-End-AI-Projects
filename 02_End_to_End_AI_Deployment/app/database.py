
import os
import hashlib
import hmac
import logging
import secrets
import socket
import ssl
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
from sqlalchemy.exc import ArgumentError, OperationalError

# Database configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "connecttel.db")
_DATABASE_URL_FROM_ENV = bool(os.getenv("DATABASE_URL"))

from dotenv import load_dotenv

load_dotenv(os.path.join(BASE_DIR, "..", ".env"))

DATABASE_URL_SOURCE = (
    "process_environment"
    if _DATABASE_URL_FROM_ENV
    else "dotenv"
    if os.getenv("DATABASE_URL")
    else "local_sqlite_default"
)

logger = logging.getLogger(__name__)
SSL_MODES = ("require", "verify-ca", "verify-full")
SUPABASE_POOLER_SUFFIX = ".pooler.supabase.com"


def _resolve_database_url(database_url, is_render, db_path):
    if not database_url:
        if not is_render:
            return f"sqlite:///{db_path}"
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
        if not is_render:
            return database_url
        raise RuntimeError(
            "SQLite is not supported on Render; configure PostgreSQL."
        )

    if is_render and parsed_url.drivername != "postgresql+psycopg":
        raise RuntimeError(
            "Render DATABASE_URL must use the SQLAlchemy Psycopg 3 driver."
        )

    sslmode = parsed_url.query.get("sslmode")
    is_supabase_pooler = (
        (parsed_url.host or "").lower().endswith(SUPABASE_POOLER_SUFFIX)
    )

    if is_render and sslmode not in SSL_MODES:
        raise RuntimeError(
            "Render DATABASE_URL must enable SSL with sslmode=require or stricter."
        )

    if is_supabase_pooler:
        if sslmode is None:
            parsed_url = parsed_url.update_query_dict({"sslmode": "require"})
            return parsed_url.render_as_string(hide_password=False)
        if sslmode not in SSL_MODES:
            raise RuntimeError(
                "Supabase Session Pooler URLs must enable SSL."
            )

    return database_url


def _safe_database_error_details(error):
    original = getattr(error, "orig", error)
    sqlstate = (
        getattr(original, "sqlstate", None)
        or getattr(original, "pgcode", None)
    )
    details = str(original).lower()

    if sqlstate in ("28P01", "28000") or "password authentication failed" in details:
        category = "authentication"
    elif isinstance(original, ssl.SSLError) or any(
        marker in details
        for marker in ("ssl error", "certificate verify failed", "tlsv1 alert")
    ):
        category = "ssl_tls"
    elif isinstance(original, socket.gaierror) or any(
        marker in details
        for marker in (
            "could not translate host name",
            "name or service not known",
            "getaddrinfo failed",
        )
    ):
        category = "dns"
    elif isinstance(original, (TimeoutError, ConnectionError, socket.timeout)) or any(
        marker in details
        for marker in (
            "connection timed out",
            "connection refused",
            "network is unreachable",
            "no route to host",
        )
    ):
        category = "network"
    else:
        category = "database"

    return category, sqlstate or "unavailable"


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
print(
    "DB CONFIG: "
    f"SOURCE={DATABASE_URL_SOURCE}, "
    f"SUPABASE_POOLER={str((engine.url.host or '').lower().endswith(SUPABASE_POOLER_SUFFIX))}, "
    f"SSL_CONFIGURED={str(engine.url.query.get('sslmode') in SSL_MODES)}"
)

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
    try:
        Base.metadata.create_all(bind=engine)
    except OperationalError as error:
        category, sqlstate = _safe_database_error_details(error)
        logger.error(
            "Database initialization failed: category=%s, driver=%s, "
            "config_source=%s, sqlstate=%s",
            category,
            engine.url.drivername,
            DATABASE_URL_SOURCE,
            sqlstate,
        )
        raise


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
