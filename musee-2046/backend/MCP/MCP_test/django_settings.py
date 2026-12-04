"""Django settings for the MCP proof of concept only.

They extend the shared `config.settings` without modifying it:
    python manage.py runserver --settings=MCP.MCP_test.django_settings
"""

import os

# The shared settings refuse to load without a secret key; supply a dev-only one.
os.environ.setdefault("DJANGO_SECRET_KEY", "mcp-test-local-only-not-secret")

from config.settings import *  # noqa: E402,F401,F403
from config.settings import INSTALLED_APPS  # noqa: E402

INSTALLED_APPS = [*INSTALLED_APPS, *(["rest_framework"] if "rest_framework" not in INSTALLED_APPS else [])]
ROOT_URLCONF = "MCP.MCP_test.django_urls"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
