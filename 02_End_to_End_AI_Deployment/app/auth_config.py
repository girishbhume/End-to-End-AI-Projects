from pathlib import Path
import os

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

try:
    RESET_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("RESET_TOKEN_EXPIRE_MINUTES", "15")
    )
except ValueError:
    RESET_TOKEN_EXPIRE_MINUTES = 15

if not 5 <= RESET_TOKEN_EXPIRE_MINUTES <= 60:
    RESET_TOKEN_EXPIRE_MINUTES = 15
