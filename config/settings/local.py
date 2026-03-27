from .base import *  # noqa: F401, F403
from .base import BASE_DIR  # noqa: F811

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

# Use SQLite for local development
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# CORS — allow the Next.js dev server
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
]

# Email — log to console in development
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Celery — run tasks synchronously in development
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
