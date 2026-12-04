"""REST endpoints serving the museum data, mounted under /api/mcp-test/."""

import hmac
import os

from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from . import store
from .serializers import YEAR_MAX, YEAR_MIN, AchievementSerializer

# Optional shared secret for writes. When set, POST requests must send it in
# the X-MCP-Token header (the MCP server reads the same variable).
WRITE_TOKEN_ENV = "MCP_TEST_WRITE_TOKEN"


def _write_allowed(request) -> bool:
    expected = os.environ.get(WRITE_TOKEN_ENV)
    if not expected:
        return True
    return hmac.compare_digest(request.headers.get("X-MCP-Token", ""), expected)


def _filters(params) -> dict:
    """Reads the optional filters. Raises ValueError with a readable message."""
    filters = {k: params.get(k) or None for k in ("room_id", "domain", "reality_status")}
    if filters["reality_status"] and filters["reality_status"] not in store.REALITY_STATUSES:
        raise ValueError(f"reality_status must be one of: {', '.join(store.REALITY_STATUSES)}.")
    for key in ("year_from", "year_to"):
        raw = params.get(key)
        if raw in (None, ""):
            filters[key] = None
        elif raw.isdigit() and YEAR_MIN <= int(raw) <= YEAR_MAX:
            filters[key] = int(raw)
        else:
            raise ValueError(f"{key} must be a year between {YEAR_MIN} and {YEAR_MAX}.")
    return filters


def _bad_request(message, **extra):
    return Response({"error": message, **extra}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def overview(request):
    return Response(store.get_overview())


@api_view(["GET", "POST"])
@authentication_classes([])
@permission_classes([])
def achievements(request):
    if request.method == "GET":
        try:
            items = store.list_achievements(**_filters(request.query_params))
        except ValueError as exc:
            return _bad_request(str(exc))
        return Response({"count": len(items), "achievements": items})

    if not _write_allowed(request):
        return Response({"error": "Missing or invalid X-MCP-Token header."}, status=status.HTTP_403_FORBIDDEN)

    serializer = AchievementSerializer(data=request.data)
    if not serializer.is_valid():
        return _bad_request("Invalid achievement.", fields=serializer.errors)
    record = serializer.to_record()

    # ?dry_run=1 validates and returns the record without saving it: used for the confirmation preview.
    if request.query_params.get("dry_run") in ("1", "true"):
        return Response({"dry_run": True, "achievement": {"id": store.preview_id(), **record}})

    try:
        achievement = store.add_achievement(record)
    except ValueError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_409_CONFLICT)
    return Response({"achievement": achievement}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def search(request):
    query = request.query_params.get("q", "").strip()
    if not 2 <= len(query) <= 100:
        return _bad_request("Parameter 'q' must be 2 to 100 characters.")
    try:
        filters = _filters(request.query_params)
    except ValueError as exc:
        return _bad_request(str(exc))
    items = store.search_achievements(query, **filters)
    return Response({"query": query, "count": len(items), "achievements": items})


@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def achievement_detail(request, achievement_id):
    achievement = store.get_achievement(achievement_id)
    if achievement is None:
        return Response({"error": f"No achievement with id '{achievement_id}'."}, status=status.HTTP_404_NOT_FOUND)
    return Response({"achievement": achievement})
