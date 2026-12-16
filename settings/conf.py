import os

DJANGO_SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "django-insecure-university-system-development-only",
)

DJANGO_DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() in {
    "1",
    "true",
    "yes",
    "on",
}

DJANGO_ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379")

CELERY_BROKER_URL = os.getenv(
    "CELERY_BROKER_URL",
    f"{REDIS_URL}/1",
)

CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND",
    f"{REDIS_URL}/2",
)