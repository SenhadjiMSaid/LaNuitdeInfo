"""One ASGI app for hosting (Render): the website, Django and the MCP server behind one HTTPS address.

  /mcp        MCP Streamable HTTP server (token required)
  /static/... admin and DRF assets
  /api/, /admin/   Django (/api/, /api/mcp/, /admin/)
  anything    the website: a file of deploy/site/ (static build of musee-2046/frontend, see
              build_site.sh), else its single-page shell _shell.html. Without deploy/site/: Django.

The MCP server still talks to Django over HTTP (MUSEUM_API_BASE_URL, this same process),
never through the database. Started by render_start.sh with uvicorn, from backend/.
"""

import mimetypes
import os
import sys
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "MCP.django_settings")
PORT = os.environ.get("PORT", "8000")
os.environ.setdefault("MUSEUM_API_BASE_URL", f"http://127.0.0.1:{PORT}/api/mcp/")

from django.core.asgi import get_asgi_application  # noqa: E402

django_app = get_asgi_application()  # also validates Django's public-mode secrets

# The MCP server lives in its own folder (defi-mcp/mcp_server at the repository root).
MCP_SERVER_DIR = Path(os.environ.get("MCP_SERVER_DIR", Path(__file__).resolve().parents[4] / "defi-mcp" / "mcp_server"))
sys.path.insert(0, str(MCP_SERVER_DIR))
import server as mcp_module  # noqa: E402
from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402
from starlette.responses import FileResponse  # noqa: E402
from starlette.staticfiles import StaticFiles  # noqa: E402

TOKEN = os.environ.get("MCP_HTTP_TOKEN", "")
if len(TOKEN) < 24 or mcp_module.api.token in ("", mcp_module.DEV_TOKEN) or len(mcp_module.api.token) < 24:
    sys.exit("Refusing to serve publicly without MCP_HTTP_TOKEN and MUSEUM_API_TOKEN (24+ characters each).")

public_hosts = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
                if h.strip() and h.strip() not in ("127.0.0.1", "localhost")]
security = TransportSecuritySettings(  # DNS rebinding protection
    allowed_hosts=public_hosts,
    allowed_origins=[f"https://{h}" for h in public_hosts],
)
mcp_app = mcp_module._require_token(
    mcp_module.server.streamable_http_app(streamable_http_path="/mcp", transport_security=security), TOKEN)
static_app = StaticFiles(packages=[("django.contrib.admin", "static"), ("rest_framework", "static")])

# Some systems lack these types; without them images and the manifest are sent as octet-stream.
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("application/manifest+json", ".webmanifest")

SITE_DIR = Path(os.environ.get("MUSEUM_SITE_DIR", Path(__file__).resolve().parent / "site")).resolve()
SITE_SHELL = SITE_DIR / "_shell.html"
site_app = StaticFiles(directory=SITE_DIR) if SITE_SHELL.is_file() else None
DJANGO_PREFIXES = ("/api/", "/admin")


async def serve_site(scope, receive, send):
    """A built file when it exists (assets, images, icons), otherwise the app shell (client routing)."""
    path = scope.get("path", "/")
    candidate = (SITE_DIR / path.lstrip("/")).resolve()
    if path != "/" and candidate.is_file() and SITE_DIR in candidate.parents:
        headers = {"cache-control": "public, max-age=31536000, immutable"} if path.startswith("/assets/") else {}
        response = FileResponse(candidate, headers=headers)
    else:
        response = FileResponse(SITE_SHELL, media_type="text/html", headers={"cache-control": "no-cache"})
    return await response(scope, receive, send)


async def app(scope, receive, send):
    if scope["type"] == "lifespan":  # starts the MCP session manager
        return await mcp_app(scope, receive, send)
    path = scope.get("path", "")
    if path == "/mcp" or path.startswith("/mcp/"):
        return await mcp_app(scope, receive, send)
    if path.startswith("/static/"):
        return await static_app({**scope, "path": path[len("/static"):], "root_path": ""}, receive, send)
    if site_app and scope["type"] == "http" and scope.get("method") in ("GET", "HEAD")             and not path.startswith(DJANGO_PREFIXES):
        return await serve_site(scope, receive, send)
    return await django_app(scope, receive, send)
