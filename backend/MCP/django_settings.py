"""Django settings for the Musée 2046 MCP backend.

They extend the shared `config.settings` without modifying it:
    python manage.py runserver 127.0.0.1:8000 --settings=MCP.django_settings

The MCP app uses its own SQLite file (MCP/data/mcp.sqlite3) so it never touches the
team's database. The team's own API (/api/...) keeps working unchanged next to /api/mcp/.
To merge later: add "MCP.museum_api" to INSTALLED_APPS, copy the MCP settings below and
include "MCP.museum_api.urls" under "api/mcp/" in config/urls.py.
"""

import os
from pathlib import Path

# Dev-only defaults for this settings file (a .env or real environment variables win).
os.environ.setdefault("DJANGO_SECRET_KEY", "mcp-local-dev-only-not-secret")
os.environ.setdefault("DJANGO_DEBUG", "True")

from config.settings import *  # noqa: E402,F401,F403
from config.settings import INSTALLED_APPS  # noqa: E402
from config import settings as _shared  # noqa: E402

SHARED_REST_FRAMEWORK = getattr(_shared, "REST_FRAMEWORK", {})

MCP_DIR = Path(__file__).resolve().parent

INSTALLED_APPS = [*INSTALLED_APPS, *(app for app in ("rest_framework", "MCP.museum_api") if app not in INSTALLED_APPS)]
ROOT_URLCONF = "MCP.django_urls"
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("MCP_DB_PATH", str(MCP_DIR / "data" / "mcp.sqlite3")),
    }
}

# The team's API keeps its own permissions and error format: the MCP views set their
# permissions explicitly, and the MCP exception handler hands other views to the team's handler.
REST_FRAMEWORK = {
    **SHARED_REST_FRAMEWORK,
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "MCP.museum_api.auth.ServiceTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "museum_write": os.environ.get("MUSEUM_WRITE_RATE", "60/hour"),
        "museum_service_write": os.environ.get("MUSEUM_SERVICE_WRITE_RATE", "1000/hour"),
    },
    "EXCEPTION_HANDLER": "MCP.museum_api.views.exception_handler",
}
SHARED_EXCEPTION_HANDLER = SHARED_REST_FRAMEWORK.get("EXCEPTION_HANDLER")

# Shared secret the MCP server sends as "Authorization: Bearer <token>" for write requests.
# The default only exists for local development: set MUSEUM_API_TOKEN everywhere else.
MUSEUM_API_TOKEN = os.environ.get("MUSEUM_API_TOKEN") or ("dev-museum-token" if DEBUG else "")  # noqa: F405

# Base URL of the future website, used to build shareable links (visits, activities).
MUSEUM_FRONTEND_URL = os.environ.get("MUSEUM_FRONTEND_URL", "http://localhost:5173")

# Where the original dataset lives. It is only read, never written.
MUSEUM_SEED_PATH = MCP_DIR / "data" / "museum_database.json"
