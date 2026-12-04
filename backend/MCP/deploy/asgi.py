"""One ASGI app for hosting (Render): Django and the MCP server behind a single HTTPS address.

  /mcp        MCP Streamable HTTP server (token required)
  /static/... admin and DRF assets
  anything    Django (/api/, /api/mcp/, /admin/)

The MCP server still talks to Django over HTTP (MUSEUM_API_BASE_URL, this same process),
never through the database. Started by render_start.sh with uvicorn, from backend/.
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "MCP.django_settings")
PORT = os.environ.get("PORT", "8000")
os.environ.setdefault("MUSEUM_API_BASE_URL", f"http://127.0.0.1:{PORT}/api/mcp/")

from django.core.asgi import get_asgi_application  # noqa: E402

django_app = get_asgi_application()  # also validates Django's public-mode secrets

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp_server"))
import server as mcp_module  # noqa: E402
from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402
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


async def app(scope, receive, send):
    if scope["type"] == "lifespan":  # starts the MCP session manager
        return await mcp_app(scope, receive, send)
    path = scope.get("path", "")
    if path == "/mcp" or path.startswith("/mcp/"):
        return await mcp_app(scope, receive, send)
    if path.startswith("/static/"):
        return await static_app({**scope, "path": path[len("/static"):], "root_path": ""}, receive, send)
    return await django_app(scope, receive, send)
