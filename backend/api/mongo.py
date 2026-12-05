"""MongoDB connection (PyMongo). The client is created lazily and reused."""
import threading

from django.conf import settings
from pymongo import ASCENDING, DESCENDING, MongoClient

_lock = threading.Lock()
_db = None


def get_db():
    global _db
    if _db is None:
        with _lock:
            if _db is None:
                # tz_aware=True -> datetimes come back as UTC-aware, so isoformat()
                # ends with +00:00 and the browser shows the correct local time.
                client = MongoClient(
                    settings.MONGODB_URI,
                    serverSelectionTimeoutMS=10000,
                    tz_aware=True,
                )
                try:
                    client.admin.command("ping")  # fail fast if MongoDB is not running
                    db = client[settings.DATABASE_NAME]
                    db.users.create_index("email", unique=True)
                    db.resumes.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
                    db.analyses.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
                except Exception:
                    client.close()
                    raise
                _db = db
    return _db
