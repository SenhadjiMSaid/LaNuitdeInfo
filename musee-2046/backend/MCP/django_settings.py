"""Django settings for the Musée 2046 MCP backend.

They extend the shared `config.settings` without modifying it:
    python manage.py runserver 127.0.0.1:8000 --settings=MCP.django_settings

The MCP app uses its own SQLite file (MCP/data/mcp.sqlite3) so it never touches the
team's database. The team's own API (/api/...) keeps working unchanged next to /api/mcp/.
To merge later: add "MCP.museum_api" to INSTALLED_APPS, copy the MCP settings below and
include "MCP.museum_api.urls" under "api/mcp/" in config/urls.py.

Local vs public
---------------
Locally (DJANGO_ALLOWED_HOSTS only lists localhost names) development defaults apply:
DEBUG on, a dev secret key and the dev service token "dev-museum-token".
As soon as DJANGO_ALLOWED_HOSTS contains a public name, the server is "public": DEBUG is
forced off, HTTPS cookies are used, and it refuses to start unless DJANGO_SECRET_KEY and
MUSEUM_API_TOKEN are set to real secrets (the public dev values are rejected).
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

MCP_DIR = Path(__file__).resolve().parent
load_dotenv(MCP_DIR.parent / ".env")  # same file the shared settings read; real env vars win

DEV_SECRET_KEY = "mcp-local-dev-only-not-secret"
DEV_API_TOKEN = "dev-museum-token"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "[::1]", "testserver"}

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
                 if h.strip()]
PUBLIC_HOSTS = [h for h in ALLOWED_HOSTS if h not in LOCAL_HOSTS]
IS_PUBLIC = bool(PUBLIC_HOSTS)

if IS_PUBLIC:
    secret = os.environ.get("DJANGO_SECRET_KEY", "")
    token = os.environ.get("MUSEUM_API_TOKEN", "")
    problems = []
    if len(secret) < 40 or secret == DEV_SECRET_KEY:
        problems.append("DJANGO_SECRET_KEY must be a random secret of at least 40 characters")
    if len(token) < 24 or token == DEV_API_TOKEN:
        problems.append("MUSEUM_API_TOKEN must be a random secret of at least 24 characters")
    if problems:
        raise ImproperlyConfigured(
            f"Public deployment ({', '.join(PUBLIC_HOSTS)}) refused: " + "; ".join(problems) + ". "
            "Generate values with: python -c \"import secrets; print(secrets.token_urlsafe(48))\"")
    os.environ["DJANGO_DEBUG"] = "False"
else:
    os.environ.setdefault("DJANGO_SECRET_KEY", DEV_SECRET_KEY)
    os.environ.setdefault("DJANGO_DEBUG", "True")

from config.settings import *  # noqa: E402,F401,F403
from config.settings import INSTALLED_APPS  # noqa: E402
from config import settings as _shared  # noqa: E402

SHARED_REST_FRAMEWORK = getattr(_shared, "REST_FRAMEWORK", {})

INSTALLED_APPS = [*INSTALLED_APPS, *(app for app in ("rest_framework", "MCP.museum_api") if app not in INSTALLED_APPS)]
ROOT_URLCONF = "MCP.django_urls"
if IS_PUBLIC:
    DEBUG = False
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    CSRF_TRUSTED_ORIGINS = [f"https://{h.lstrip('.')}" for h in PUBLIC_HOSTS]
    # Behind an HTTPS reverse proxy (tunnel, PaaS): trust its X-Forwarded-Proto header.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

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
        # Visits composed on the website without an account (per IP address).
        "museum_visit_web": os.environ.get("MUSEUM_VISIT_RATE", "20/hour"),
    },
    # Number of reverse proxies in front of Django. 0 = ignore X-Forwarded-For (it can be forged);
    # set MUSEUM_NUM_PROXIES=1 behind one proxy so rate limits see the real client address.
    "NUM_PROXIES": int(os.environ.get("MUSEUM_NUM_PROXIES", "0")),
    "EXCEPTION_HANDLER": "MCP.museum_api.views.exception_handler",
}
SHARED_EXCEPTION_HANDLER = SHARED_REST_FRAMEWORK.get("EXCEPTION_HANDLER")

# Shared secret the MCP server sends as "Authorization: Bearer <token>" for write requests.
# The dev default is only accepted locally (see the module docstring).
MUSEUM_API_TOKEN = os.environ.get("MUSEUM_API_TOKEN") or ("" if IS_PUBLIC else DEV_API_TOKEN)

# Where the original dataset lives. It is only read, never written.
MUSEUM_SEED_PATH = MCP_DIR / "data" / "museum_database.json"

# The website (frontend), used to build links in API and MCP responses.
# Default: on a public host the site is served by the same service (deploy/asgi.py); locally, vite on 8080.
MUSEUM_FRONTEND_URL = os.environ.get(
    "MUSEUM_FRONTEND_URL", f"https://{PUBLIC_HOSTS[0]}" if IS_PUBLIC else "http://localhost:8080")
# The website's dev server (vite, port 8080) and the site address may call the API from the browser.
CORS_ALLOWED_ORIGINS = list(dict.fromkeys([
    *globals().get("CORS_ALLOWED_ORIGINS", []), "http://localhost:8080", "http://127.0.0.1:8080",
    *([MUSEUM_FRONTEND_URL.rstrip("/")] if MUSEUM_FRONTEND_URL.startswith("http") else []),
]))
# Page paths of the website. Change them here if the frontend uses other routes.
MUSEUM_FRONTEND_ROUTES = {
    "achievement": "expo/{id}",
    "room": "salle/{id}",
    "visit": "visite/{id}",
    "visit_edit": "visite/{id}?cle={key}",
    "activity": "quiz/{id}",
    "activity_edit": "quiz/{id}?cle={key}",
}
# The frontend's data file: images, alt texts and the intro story are read from it (never written).
MUSEUM_FRONTEND_DATA_PATH = Path(os.environ.get(
    "MUSEUM_FRONTEND_DATA_PATH", MCP_DIR.parent.parent / "frontend" / "src" / "data" / "expositions.json"))

# The website can send our edit-key header from the browser.
try:
    from corsheaders.defaults import default_headers
    CORS_ALLOW_HEADERS = (*default_headers, "x-edit-key")
except ImportError:  # corsheaders not installed: no browser access anyway
    pass
# Extra browser origins as regexes, comma-separated, e.g. ^https://[a-z0-9-]+\.lovable\.app$
CORS_ALLOWED_ORIGIN_REGEXES = [r.strip() for r in os.environ.get("MUSEUM_CORS_ORIGIN_REGEXES", "").split(",")
                               if r.strip()]
