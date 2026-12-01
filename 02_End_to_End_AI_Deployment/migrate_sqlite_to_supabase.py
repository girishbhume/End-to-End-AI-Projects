
import sqlite3
import sys
from pathlib import Path
from datetime import datetime, timezone

from sqlalchemy import text

BASE_DIR = Path(__file__).resolve().parent
APP_DIR = BASE_DIR / "app"
BACKUP_DB = APP_DIR / "connecttel_before_supabase.db"

sys.path.insert(0, str(APP_DIR))
from database import engine


def convert_datetime(value):
    if value is None:
        return None

    dt = datetime.fromisoformat(str(value))

    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)

    return dt


def main():
    if not BACKUP_DB.exists():
        raise FileNotFoundError("SQLite backup file not found.")

    source = sqlite3.connect(str(BACKUP_DB))
    source.row_factory = sqlite3.Row

    try:
        users = [dict(row) for row in source.execute(
            "SELECT * FROM users ORDER BY id"
        ).fetchall()]

        predictions = [dict(row) for row in source.execute(
            "SELECT * FROM predictions ORDER BY id"
        ).fetchall()]
    finally:
        source.close()

    if len(users) != 4 or len(predictions) != 16:
        raise RuntimeError(
            "Backup counts do not match expected counts. Migration stopped."
        )

    for user in users:
        user["created_at"] = convert_datetime(user["created_at"])
        user["reset_token_expires_at"] = convert_datetime(
            user["reset_token_expires_at"]
        )

    for prediction in predictions:
        prediction["created_at"] = convert_datetime(
            prediction["created_at"]
        )

    with engine.begin() as conn:
        existing_users = conn.execute(
            text("SELECT COUNT(*) FROM public.users")
        ).scalar_one()

        existing_predictions = conn.execute(
            text("SELECT COUNT(*) FROM public.predictions")
        ).scalar_one()

        if existing_users != 0 or existing_predictions != 0:
            raise RuntimeError(
                "Destination is no longer empty. Migration stopped."
            )

        conn.execute(
            text("""
                INSERT INTO public.users
                (id, name, email, password_hash, created_at,
                 reset_token_hash, reset_token_expires_at)
                VALUES
                (:id, :name, :email, :password_hash, :created_at,
                 :reset_token_hash, :reset_token_expires_at)
            """),
            users
        )

        conn.execute(
            text("""
                INSERT INTO public.predictions
                (id, user_id, created_at, churn_prediction,
                 churn_result, churn_probability, risk_level, customer_data)
                VALUES
                (:id, :user_id, :created_at, :churn_prediction,
                 :churn_result, :churn_probability, :risk_level, :customer_data)
            """),
            predictions
        )

        conn.execute(text("""
            SELECT setval(
                pg_get_serial_sequence('public.users', 'id'),
                COALESCE((SELECT MAX(id) FROM public.users), 1),
                EXISTS(SELECT 1 FROM public.users)
            )
        """))

        conn.execute(text("""
            SELECT setval(
                pg_get_serial_sequence('public.predictions', 'id'),
                COALESCE((SELECT MAX(id) FROM public.predictions), 1),
                EXISTS(SELECT 1 FROM public.predictions)
            )
        """))

        final_users = conn.execute(
            text("SELECT COUNT(*) FROM public.users")
        ).scalar_one()

        final_predictions = conn.execute(
            text("SELECT COUNT(*) FROM public.predictions")
        ).scalar_one()

        if final_users != 4 or final_predictions != 16:
            raise RuntimeError("Migration verification failed.")

    print("Migration completed successfully.")
    print("Users migrated:", final_users)
    print("Predictions migrated:", final_predictions)
    print("Original SQLite backup preserved.")


if __name__ == "__main__":
    main()
