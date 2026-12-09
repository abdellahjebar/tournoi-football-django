"""Test runs: same database engine as production, fast hashing, no static manifest."""

from .base import *  # noqa: F403

DEBUG = False
ALLOWED_HOSTS = ["testserver"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Test indices never touch the development ones.
ELASTICSEARCH_INDEX_PREFIX = "test-tournoi"
# Saving a row indexes nothing, except in the tests that turn it on (apps/recherche/tests).
ELASTICSEARCH_DSL_AUTOSYNC = False
