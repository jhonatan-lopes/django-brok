"""Minimal test settings for django-brok app."""

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "foobar"

DEBUG = True

ALLOWED_HOSTS = []


INSTALLED_APPS = [
    "brok",
    "tests.sample",
]


DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

USE_TZ = True

LANGUAGE_CODE = "en-GB"

TIME_ZONE = "Europe/London"
