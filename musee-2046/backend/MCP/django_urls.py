"""Root URLconf for the MCP backend: the shared routes plus /api/mcp/."""

from django.urls import include, path

from config.urls import urlpatterns as shared_urlpatterns

urlpatterns = [
    *shared_urlpatterns,
    path("api/mcp/", include("MCP.museum_api.urls")),
]
