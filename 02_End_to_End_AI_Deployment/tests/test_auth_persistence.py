import tempfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

APP_DIR = Path(__file__).resolve().parents[1] / "app"
PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(PROJECT_DIR))

from auth import authenticate_user, register_user
from database import Base, Prediction, User, init_db
from verify_database_connection import verify_database


class AuthPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "auth-test.db"
        self.engine = self._create_engine()
        Base.metadata.create_all(bind=self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

    def tearDown(self):
        self.engine.dispose()
        self.temp_dir.cleanup()

    def _create_engine(self):
        return create_engine(
            URL.create("sqlite", database=str(self.database_path)),
            connect_args={"check_same_thread": False},
        )

    def test_registration_login_duplicate_rejection_and_restart(self):
        with self.session_factory() as db:
            success, _ = register_user(
                db, "Existing User", "EXISTING@example.com", "correct horse"
            )
            self.assertTrue(success)
            user = db.query(User).filter_by(
                email="existing@example.com"
            ).one()
            self.assertNotEqual(user.password_hash, "correct horse")

        self.engine.dispose()
        self.engine = self._create_engine()
        self.session_factory = sessionmaker(bind=self.engine)

        with self.session_factory() as db:
            user = authenticate_user(
                db, "existing@example.com", "correct horse"
            )
            self.assertIsNotNone(user)
            self.assertIsNone(
                authenticate_user(
                    db, "existing@example.com", "incorrect password"
                )
            )

            success, message = register_user(
                db, "Duplicate User", " Existing@Example.com ", "another password"
            )
            self.assertFalse(success)
            self.assertIn("already exists", message)

    def test_prediction_queries_are_scoped_to_user(self):
        with self.session_factory() as db:
            register_user(db, "User One", "one@example.com", "password one")
            register_user(db, "User Two", "two@example.com", "password two")
            users = {
                user.email: user.id
                for user in db.query(User).order_by(User.id).all()
            }
            for email, prediction_id in (
                ("one@example.com", 101),
                ("two@example.com", 202),
            ):
                db.add(
                    Prediction(
                        id=prediction_id,
                        user_id=users[email],
                        churn_prediction=0,
                        churn_result="No Churn",
                        churn_probability=0.1,
                        risk_level="Low",
                        customer_data="{}",
                    )
                )
            db.commit()

            first_user_predictions = (
                db.query(Prediction)
                .filter(Prediction.user_id == users["one@example.com"])
                .all()
            )

            self.assertEqual(
                [prediction.id for prediction in first_user_predictions],
                [101],
            )

    def test_database_initialization_runs_once_per_process(self):
        init_db.cache_clear()
        try:
            with patch("database.Base.metadata.create_all") as create_all:
                init_db()
                init_db()
                create_all.assert_called_once()
        finally:
            init_db.cache_clear()

    def test_database_diagnostic_is_read_only_and_checks_users_table(self):
        with self.session_factory() as db:
            register_user(db, "Diagnostic User", "diagnostic@example.com", "password")
            user_count_before = db.query(User).count()

        result = verify_database(self.engine, User)

        with self.session_factory() as db:
            user_count_after = db.query(User).count()

        self.assertTrue(result.select_one)
        self.assertTrue(result.users_table)
        self.assertEqual(user_count_after, user_count_before)

    def test_database_diagnostic_reports_missing_users_table(self):
        empty_engine = create_engine("sqlite:///:memory:")
        try:
            result = verify_database(empty_engine, User)
        finally:
            empty_engine.dispose()

        self.assertTrue(result.select_one)
        self.assertFalse(result.users_table)
        self.assertEqual(result.failed_stage, "users_table")


if __name__ == "__main__":
    unittest.main()
