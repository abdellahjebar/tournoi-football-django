import importlib
import os
from unittest import mock

import environ
from django.test import SimpleTestCase


def load_settings(module: str, **env: str):
    """Import a settings module in isolation: only the given variables, no local .env file."""
    base_env = {"DJANGO_SECRET_KEY": "test-only", "DATABASE_URL": "postgres://u:p@localhost:5432/db"}
    with (
        mock.patch.dict(os.environ, {**base_env, **env}),
        mock.patch.object(environ.Env, "read_env"),
    ):
        for key in ("DJANGO_DEBUG", "DJANGO_SECURE_SSL_REDIRECT"):
            if key not in env:
                os.environ.pop(key, None)
        for name in ("config.settings.base", module):
            importlib.import_module(name)
        return importlib.reload(importlib.import_module(module))


class ProductionSettingsTests(SimpleTestCase):
    def test_secure_by_default(self):
        prod = load_settings("config.settings.prod")

        self.assertFalse(prod.DEBUG)
        self.assertFalse(prod.UI_CATALOGUE)
        self.assertTrue(prod.SECURE_SSL_REDIRECT)
        self.assertTrue(prod.SESSION_COOKIE_SECURE)
        self.assertTrue(prod.CSRF_COOKIE_SECURE)
        self.assertGreaterEqual(prod.SECURE_HSTS_SECONDS, 31536000)

    def test_debug_cannot_be_enabled_by_environment(self):
        prod = load_settings("config.settings.prod", DJANGO_DEBUG="true")

        self.assertFalse(prod.DEBUG)

    def test_https_redirect_can_be_relaxed_for_a_local_container(self):
        prod = load_settings("config.settings.prod", DJANGO_SECURE_SSL_REDIRECT="false")

        self.assertFalse(prod.SECURE_SSL_REDIRECT)


class BaseSettingsTests(SimpleTestCase):
    def test_debug_is_off_unless_asked(self):
        base = load_settings("config.settings.base")

        self.assertFalse(base.DEBUG)

    def test_french_locale_and_paris_time(self):
        base = load_settings("config.settings.base")

        self.assertEqual(base.LANGUAGE_CODE, "fr-fr")
        self.assertEqual(base.TIME_ZONE, "Europe/Paris")


class DevelopmentSettingsTests(SimpleTestCase):
    def test_debug_on_and_browsable_api(self):
        dev = load_settings("config.settings.dev")

        self.assertTrue(dev.DEBUG)
        self.assertTrue(dev.UI_CATALOGUE)
        self.assertIn("rest_framework.renderers.BrowsableAPIRenderer", dev.REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"])
