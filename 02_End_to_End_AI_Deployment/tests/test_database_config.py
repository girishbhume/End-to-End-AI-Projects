import sys
import unittest
from pathlib import Path

from sqlalchemy.engine import make_url

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))

from database import _resolve_database_url


POOLER_URL = (
    "postgresql+psycopg://postgres.cwlhytjtujisuyiujtjf:"
    "p%40ss%3Aword@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres"
)


class DatabaseConfigTests(unittest.TestCase):
    def test_local_supabase_pooler_defaults_to_required_ssl(self):
        resolved_url = _resolve_database_url(
            POOLER_URL,
            is_render=False,
            db_path="connecttel.db",
        )
        parsed_url = make_url(resolved_url)

        self.assertEqual(parsed_url.query.get("sslmode"), "require")
        self.assertEqual(parsed_url.password, "p@ss:word")

    def test_local_supabase_pooler_preserves_strict_ssl_mode(self):
        url = POOLER_URL + "?sslmode=verify-full"

        resolved_url = _resolve_database_url(
            url,
            is_render=False,
            db_path="connecttel.db",
        )

        self.assertEqual(resolved_url, url)

    def test_local_supabase_pooler_rejects_insecure_ssl_mode(self):
        url = POOLER_URL + "?sslmode=disable"

        with self.assertRaisesRegex(RuntimeError, "must enable SSL"):
            _resolve_database_url(
                url,
                is_render=False,
                db_path="connecttel.db",
            )

    def test_render_still_requires_ssl(self):
        with self.assertRaisesRegex(RuntimeError, "must enable SSL"):
            _resolve_database_url(
                POOLER_URL,
                is_render=True,
                db_path="connecttel.db",
            )


if __name__ == "__main__":
    unittest.main()
