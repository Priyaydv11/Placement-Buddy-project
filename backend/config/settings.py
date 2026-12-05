"""Django settings for Placement Buddy.

MongoDB is the only database and is accessed through PyMongo (see api/mongo.py),
so Django's SQL ORM is intentionally disabled (DATABASES = {}).
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
DEBUG = os.getenv("DEBUG", "True").lower() in ("1", "true", "yes")
ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]

INSTALLED_APPS = ["api"]

MIDDLEWARE = [
    "api.middleware.SimpleCorsMiddleware",
    "api.middleware.JsonErrorMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# No SQL database: MongoDB is used directly through PyMongo.
DATABASES = {}

APPEND_SLASH = False
USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Custom project settings
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "placement_buddy")
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
CORS_ALLOWED_ORIGINS = {FRONTEND_ORIGIN, "http://localhost:3000", "http://127.0.0.1:3000"}
_upload = Path(os.getenv("UPLOAD_DIR", "uploads"))
UPLOAD_DIR = _upload if _upload.is_absolute() else BASE_DIR / _upload
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
JWT_EXPIRE_DAYS = 7

# Allow request bodies slightly above the upload limit so we can return a clean 413 message.
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# Print tracebacks of backend errors to the terminal running `runserver`.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"api": {"handlers": ["console"], "level": "INFO"}},
}
