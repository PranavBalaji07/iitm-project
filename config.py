"""Application configuration.

NOTE: the database URI deliberately uses its own env var (EXAM_DATABASE_URI)
so that a generic DATABASE_URL pointing at another DB is never picked up.
Only SQLite is supported by this project.
"""
import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")
    # Relative sqlite URIs are created inside the Flask ``instance/`` folder.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "EXAM_DATABASE_URI", "sqlite:///exam_management.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Pre-seeded administrator (created only if no admin exists).
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@123")

    PER_PAGE = 10
    WTF_CSRF_TIME_LIMIT = None
    MIN_PASSWORD_LENGTH = 8

    # Evaluation is allowed "start" = after the slot start time,
    # or "date" = from 00:00 of the slot date.
    EVALUATION_ALLOWED_FROM = os.environ.get("EVALUATION_ALLOWED_FROM", "start")

    # Console/file e-mail fallback (no SMTP needed).
    OUTBOX_FILE = os.environ.get("OUTBOX_FILE", "outbox.log")


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test-secret"
    ADMIN_PASSWORD = "Admin@123"
    OUTBOX_FILE = ""
