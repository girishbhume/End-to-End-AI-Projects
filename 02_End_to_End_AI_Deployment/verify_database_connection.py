"""Read-only ConnectTel database connectivity check.

Run from the deployment project root with:
    python verify_database_connection.py

The check never creates tables or reads account values.
"""

from dataclasses import dataclass
from pathlib import Path
import sys

from sqlalchemy import select, text
from sqlalchemy.engine import Engine


@dataclass(frozen=True)
class VerificationResult:
    select_one: bool
    users_table: bool
    failed_stage: str = ""
    error_type: str = ""


def verify_database(engine: Engine, user_model: type) -> VerificationResult:
    stage = "target"

    try:
        if engine.dialect.name not in {"postgresql", "sqlite"}:
            raise RuntimeError("Unsupported database dialect.")

        if engine.dialect.name == "sqlite":
            database_path = engine.url.database
            if database_path not in (None, "", ":memory:"):
                if not Path(database_path).is_file():
                    raise FileNotFoundError("SQLite database file is absent.")

        with engine.connect() as connection:
            stage = "read_only"
            if engine.dialect.name == "postgresql":
                connection.exec_driver_sql("SET TRANSACTION READ ONLY")
            else:
                connection.exec_driver_sql("PRAGMA query_only = ON")

            stage = "select_1"
            if connection.execute(text("SELECT 1")).scalar_one() != 1:
                raise RuntimeError("SELECT 1 returned an unexpected result.")

            stage = "users_table"
            connection.execute(select(user_model.id).limit(0)).first()

        return VerificationResult(select_one=True, users_table=True)
    except Exception as error:
        return VerificationResult(
            select_one=stage == "users_table",
            users_table=False,
            failed_stage=stage,
            error_type=type(error).__name__,
        )


def main() -> int:
    app_dir = Path(__file__).resolve().parent / "app"
    if str(app_dir) not in sys.path:
        sys.path.insert(0, str(app_dir))

    try:
        from database import IS_RENDER, User, engine
    except Exception as error:
        print("DATABASE_CONFIG=FAILED")
        print(f"ERROR_TYPE={type(error).__name__}")
        return 2

    pooler_host = (engine.url.host or "").lower().endswith(
        ".pooler.supabase.com"
    )
    print(
        "DATABASE_METADATA "
        f"driver={engine.url.drivername} "
        f"render={IS_RENDER} "
        f"supabase_pooler={pooler_host}"
    )

    try:
        result = verify_database(engine, User)
    finally:
        engine.dispose()

    print("SELECT_1=PASS" if result.select_one else "SELECT_1=FAIL")
    if result.users_table:
        print("USERS_TABLE=ACCESSIBLE")
    elif result.select_one:
        print("USERS_TABLE=FAILED")
    else:
        print("USERS_TABLE=NOT_CHECKED")

    if result.error_type:
        print(f"FAILED_STAGE={result.failed_stage}")
        print(f"ERROR_TYPE={result.error_type}")

    return 0 if result.select_one and result.users_table else 1


if __name__ == "__main__":
    raise SystemExit(main())
