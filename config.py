import os
from datetime import timedelta
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, ".env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-fallback-secret-key-change-in-prod"
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or (
        "sqlite:///" + os.path.join(basedir, "instance", "evoq_dev.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://127.0.0.1:5000")
    EVOQ_WHATSAPP_NUMBER = os.environ.get("EVOQ_WHATSAPP_NUMBER") or os.environ.get("WHATSAPP_NUMBER", "")
    EVOQ_BUSINESS_EMAIL = os.environ.get("EVOQ_BUSINESS_EMAIL") or os.environ.get("EVOQ_RECEIVER_EMAIL", "")

    # Security & Cookies
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_DURATION = timedelta(days=14)

    # Uploads (private outside static)
    PRIVATE_UPLOAD_FOLDER = os.path.join(basedir, "private_uploads")
    PUBLIC_UPLOAD_FOLDER = os.path.join(basedir, "app", "static", "uploads")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB

    # Mail / SMTP (Optional)
    SMTP_HOST = os.environ.get("SMTP_HOST") or os.environ.get("MAIL_SERVER", "")
    try:
        SMTP_PORT = int((os.environ.get("SMTP_PORT") or os.environ.get("MAIL_PORT") or "587").strip())
    except ValueError:
        SMTP_PORT = 587
    SMTP_USERNAME = os.environ.get("SMTP_USERNAME") or os.environ.get("MAIL_USERNAME", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD") or os.environ.get("MAIL_PASSWORD", "")
    EVOQ_RECEIVER_EMAIL = os.environ.get("EVOQ_RECEIVER_EMAIL", "")

    MAIL_SERVER = SMTP_HOST
    MAIL_PORT = SMTP_PORT
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
    MAIL_USERNAME = SMTP_USERNAME
    MAIL_PASSWORD = SMTP_PASSWORD
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER") or SMTP_USERNAME or "noreply@evoqevents.in"

    # Razorpay (Optional)
    RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
    RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")

    # Rate Limiting
    RATELIMIT_STORAGE_URI = "memory://"
    RATELIMIT_DEFAULT = "200 per day;50 per hour"

    @staticmethod
    def is_mail_configured(app):
        return bool(app.config.get("MAIL_SERVER") and app.config.get("MAIL_USERNAME"))

    @staticmethod
    def is_razorpay_configured(app):
        return bool(app.config.get("RAZORPAY_KEY_ID") and app.config.get("RAZORPAY_KEY_SECRET"))


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False
    SERVER_NAME = "localhost"


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
