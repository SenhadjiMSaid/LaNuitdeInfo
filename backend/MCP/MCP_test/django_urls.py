"""Root URLconf for the proof of concept: the shared routes plus /api/mcp-test/."""

from django.urls import include, path

from config.urls import urlpatterns as shared_urlpatterns

urlpatterns = [
    *shared_urlpatterns,
    path("api/mcp-test/", include("MCP.MCP_test.urls")),
]
