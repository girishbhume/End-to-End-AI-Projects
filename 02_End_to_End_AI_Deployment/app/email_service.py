import os
import smtplib

from email.message import EmailMessage
from dotenv import load_dotenv
from auth_config import RESET_TOKEN_EXPIRE_MINUTES

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def send_password_reset_email(recipient_email: str, reset_link: str):
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    sender_email = os.getenv("SMTP_SENDER")

    if not all([smtp_host, smtp_username, smtp_password, sender_email]):
        return False

    message = EmailMessage()
    message["Subject"] = "ConnectTel AI - Password Reset"
    message["From"] = sender_email
    message["To"] = recipient_email

    message.set_content(
        "Hello,\n\n"
        "We received a request to reset your ConnectTel AI password.\n\n"
        f"Use this link to reset your password:\n{reset_link}\n\n"
        f"This link expires in {RESET_TOKEN_EXPIRE_MINUTES} minutes and can only be used once.\n"
        "If you did not request this, you can ignore this email.\n\n"
        "ConnectTel AI Support"
    )

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
            server.starttls()
            server.login(smtp_username, smtp_password)
            server.send_message(message)

        return True

    except (smtplib.SMTPException, OSError, ValueError):
        return False
