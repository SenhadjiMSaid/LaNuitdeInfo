"""REST endpoints, mounted under /api/mcp/. See README.md for the full contract.

Errors always look like {"error": "<message>", "fields": {<field>: [<messages>]}}.
POST endpoints that create something accept ?dry_run=1: validate and return the preview
without saving (used by the MCP server to show the user what will be stored).
"""

from django.conf import settings
from django.db.models import F
from django.utils.module_loading import import_string
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import exception_handler as drf_exception_handler

from . import serializers as s
from .auth import CanEditOwnedObject, IsModerator, ReadOnlyOrAuthenticated, has_edit_key, is_service
from .models import AchievementProposal, Activity, EvidenceContribution, ModerationStatus, Visit, VisitStop
from .services import activities, catalog, contributions, graph, visits


# --- Plumbing ---------------------------------------------------------------------------

def exception_handler(exc, context):
    """MCP views: every error as {"error": message, "fields": {...}}. Other views: the team's handler."""
    view = context.get("view")
    shared = getattr(settings, "SHARED_EXCEPTION_HANDLER", None)
    if shared and view is not None and not type(view).__module__.startswith(__package__):
        return import_string(shared)(exc, context)
    if isinstance(exc, contributions.Conflict):
        return Response({"error": str(exc)}, status=status.HTTP_409_CONFLICT)
    if isinstance(exc, LookupError):
        return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)
    response = drf_exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, ValidationError):
        detail = exc.detail if isinstance(exc.detail, dict) else {"non_field_errors": exc.detail}
        response.data = {"error": "Invalid request.", "fields": detail}
    elif isinstance(exc, Http404):
        response.data = {"error": "Not found."}
    elif isinstance(response.data, dict) and "detail" in response.data:
        response.data = {"error": str(response.data["detail"])}
    return response


class WriteThrottle(SimpleRateThrottle):
    """Limits writes. Reads are not limited.

    Visitors and logged-in users: per user or IP (MUSEUM_WRITE_RATE, default 60/hour).
    The MCP service token: one shared, higher budget (MUSEUM_SERVICE_WRITE_RATE, default
    1000/hour), since every assistant user writes through it.
    """

    scope = "museum_write"

    def allow_request(self, request, view):
        if is_service(request):
            self.scope = "museum_service_write"
            self.rate = self.get_rate()
            self.num_requests, self.duration = self.parse_rate(self.rate)
        return super().allow_request(request, view)

    def get_cache_key(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return None
        ident = request.user.get_username() if request.user.is_authenticated else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class VisitCreateThrottle(WriteThrottle):
    """Creating a visit is open to the website's visitors (no account, no token): their own,
    smaller budget per IP address (MUSEUM_VISIT_RATE, default 20/hour). The MCP service and
    logged-in users keep the ordinary write limits."""

    def allow_request(self, request, view):
        if not request.user or not request.user.is_authenticated:
            self.scope = "museum_visit_web"
            self.rate = self.get_rate()
            self.num_requests, self.duration = self.parse_rate(self.rate)
        return super().allow_request(request, view)


def _valid(serializer_class, data, **context):
    serializer = serializer_class(data=data, context=context)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def _dry_run(request) -> bool:
    return request.query_params.get("dry_run") in ("1", "true")


def _origin(request) -> str:
    return "mcp" if is_service(request) else "web"


def _trusted(request) -> bool:
    """Staff and the MCP service see pending submissions in full; others only their status."""
    return is_service(request) or IsModerator().has_permission(request, None)


def _reviewer(request) -> str:
    return request.user.get_username()


# --- Published content -------------------------------------------------------------------

@api_view(["GET"])
def overview(request):
    return Response(catalog.overview())


@api_view(["GET"])
def exhibition(request):
    """The whole published museum in the website's data-file format (see catalog.exhibition)."""
    return Response(catalog.exhibition())


@api_view(["GET"])
def achievements(request):
    p = _valid(s.SearchParams, request.query_params)
    return Response(catalog.search(
        q=p["q"], tags=p["tags"], domains=p["domain"], rooms=p["room"], statuses=p["reality_status"],
        year_from=p["year_from"], year_to=p["year_to"], sort=p["sort"], page=p["page"], page_size=p["page_size"]))


@api_view(["GET"])
def achievement_detail(request, achievement_id):
    a = get_object_or_404(catalog.published(), pk=achievement_id)
    return Response({"achievement": catalog.detail(a), "related": graph.related(a.id), "disclaimer": catalog.DISCLAIMER})


@api_view(["GET"])
def compare(request):
    return Response(catalog.compare(_valid(s.CompareParams, request.query_params)["ids"]))


@api_view(["GET"])
def knowledge_graph(request):
    p = _valid(s.GraphParams, request.query_params)
    return Response(graph.explore(center=p["achievement_id"], depth=p["depth"], types=p["relation_types"],
                                  basis=p["basis"], domains=p["domain"], rooms=p["room"], max_nodes=p["max_nodes"]))


# --- Visits ------------------------------------------------------------------------------

@api_view(["POST"])
@permission_classes([AllowAny])  # the website's "Composer ma visite" form; a visit is never published
@throttle_classes([VisitCreateThrottle])
def visit_create(request):
    data = _valid(s.VisitCreateSerializer, request.data)
    title = data.pop("title")
    if _dry_run(request):
        planned = visits.plan(**data)
        return Response({"dry_run": True, "title": title, "unmatched_interests": planned["unmatched_interests"],
                         "skipped_achievements": planned["skipped_achievements"],
                         "stops": [{"position": i, "duration_minutes": st["duration_minutes"], "reason": st["reason"],
                                    "achievement": catalog.card(st["achievement"])}
                                   for i, st in enumerate(planned["stops"], start=1)]})
    try:
        visit = visits.create(title=title, created_via=_origin(request), **data)
    except ValueError as exc:
        raise ValidationError({"preferences": [str(exc)]}) from exc
    return Response({"visit": visits.serialize(visit, include_edit_key=True)}, status=status.HTTP_201_CREATED)


def _check_edit(request, obj):
    """Function views don't run object permissions by themselves."""
    permission = CanEditOwnedObject()
    if not permission.has_object_permission(request, None, obj):
        raise PermissionDenied(permission.message)


def _visit(request, visit_id) -> Visit:
    visit = get_object_or_404(Visit, pk=visit_id)
    _check_edit(request, visit)
    return visit


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([CanEditOwnedObject])
@throttle_classes([WriteThrottle])
def visit_detail(request, visit_id):
    visit = _visit(request, visit_id)
    if request.method == "PATCH":
        visit.title = _valid(s.VisitUpdateSerializer, request.data)["title"]
        visit.save()
    elif request.method == "DELETE":
        visit.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response({"visit": visits.serialize(visit)})


@api_view(["POST"])
@permission_classes([CanEditOwnedObject])
@throttle_classes([WriteThrottle])
def visit_stops(request, visit_id):
    visit = _visit(request, visit_id)
    data = _valid(s.StopCreateSerializer, request.data)
    count = visit.stops.count()
    if count >= 50:
        raise ValidationError({"stops": ["A visit has at most 50 stops."]})
    position = min(data.get("position", count + 1), count + 1)
    visit.stops.filter(position__gte=position).update(position=F("position") + 1)
    VisitStop.objects.create(
        visit=visit, achievement=data["achievement_id"], position=position, note=data.get("note", ""),
        duration_minutes=data.get("duration_minutes") or visits.stop_minutes(visit.knowledge_level, visit.audience))
    visits.renumber(visit)
    visit.save()
    return Response({"visit": visits.serialize(visit)}, status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
@permission_classes([CanEditOwnedObject])
@throttle_classes([WriteThrottle])
def visit_stop_detail(request, visit_id, stop_id):
    visit = _visit(request, visit_id)
    stop = get_object_or_404(VisitStop, pk=stop_id, visit=visit)
    if request.method == "DELETE":
        stop.delete()
        visits.renumber(visit)
    else:
        for key, value in _valid(s.StopUpdateSerializer, request.data).items():
            setattr(stop, key, value)
        stop.save()
    visit.save()
    return Response({"visit": visits.serialize(visit)})


@api_view(["POST"])
@permission_classes([CanEditOwnedObject])
@throttle_classes([WriteThrottle])
def visit_reorder(request, visit_id):
    visit = _visit(request, visit_id)
    order = _valid(s.ReorderSerializer, request.data)["stop_ids"]
    stops = {st.id: st for st in visit.stops.all()}
    if sorted(order) != sorted(stops):
        raise ValidationError({"stop_ids": [f"Give every stop id of this visit exactly once: {sorted(stops)}."]})
    for position, stop_id in enumerate(order, start=1):
        stops[stop_id].position = position
    VisitStop.objects.bulk_update(stops.values(), ["position"])
    visit.save()
    return Response({"visit": visits.serialize(visit)})


# --- Educational activities ----------------------------------------------------------------

@api_view(["POST"])
@permission_classes([ReadOnlyOrAuthenticated])
@throttle_classes([WriteThrottle])
def activity_create(request):
    data = _valid(s.ActivitySerializer, request.data)
    if _dry_run(request):
        return Response({"dry_run": True, "valid": True, "question_count": len(data["questions"]),
                         "achievements": [catalog.card(a) for a in data["achievements"]]})
    activity = activities.save(data, created_via=_origin(request))
    return Response({"activity": activities.serialize(activity, include_answers=True, include_edit_key=True)},
                    status=status.HTTP_201_CREATED)


@api_view(["GET", "PUT", "DELETE"])
@permission_classes([CanEditOwnedObject])
@throttle_classes([WriteThrottle])
def activity_detail(request, activity_id):
    activity = get_object_or_404(Activity, pk=activity_id)
    if request.method == "GET":
        # Answers are only shown to the activity's editor, so the quiz can be played fairly.
        show = request.query_params.get("include_answers") in ("1", "true") and has_edit_key(request, activity)
        return Response({"activity": activities.serialize(activity, include_answers=show)})
    _check_edit(request, activity)
    if request.method == "DELETE":
        activity.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    activity = activities.save(_valid(s.ActivitySerializer, request.data), activity=activity)
    return Response({"activity": activities.serialize(activity, include_answers=True)})


@api_view(["POST"])
@permission_classes([])
@throttle_classes([WriteThrottle])
def activity_submit(request, activity_id):
    activity = get_object_or_404(Activity, pk=activity_id)
    answers = _valid(s.SubmitSerializer, request.data)["answers"]
    try:
        return Response(activities.score(activity, answers))
    except ValueError as exc:
        raise ValidationError({"answers": [str(exc)]}) from exc


# --- Proposals -----------------------------------------------------------------------------

@api_view(["GET", "POST"])
@permission_classes([ReadOnlyOrAuthenticated])
@throttle_classes([WriteThrottle])
def proposals(request):
    if request.method == "GET":
        if not IsModerator().has_permission(request, None):
            return Response({"error": IsModerator.message}, status=status.HTTP_403_FORBIDDEN)
        items = AchievementProposal.objects.select_related("domain", "room")
        if request.query_params.get("status") in ModerationStatus.values:
            items = items.filter(status=request.query_params["status"])
        return Response({"proposals": [contributions.serialize_proposal(p) for p in items[:200]]})

    data = _valid(s.ProposalSerializer, request.data)
    contributor = data.pop("contributor_name")
    if _dry_run(request):
        return Response({"dry_run": True, **contributions.proposal_preview(data)})
    proposal = contributions.create_proposal(data, contributor, _origin(request))
    return Response({"proposal": contributions.serialize_proposal(proposal)}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def proposal_detail(request, proposal_id):
    proposal = get_object_or_404(AchievementProposal.objects.select_related("domain", "room"), pk=proposal_id)
    return Response({"proposal": contributions.serialize_proposal(proposal, public=not _trusted(request))})


@api_view(["POST"])
@permission_classes([IsModerator])
def proposal_moderate(request, proposal_id, action):
    note = _valid(s.ModerationSerializer, request.data)["note"]
    get_object_or_404(AchievementProposal, pk=proposal_id)
    if action == "approve":
        proposal = contributions.approve_proposal(proposal_id, _reviewer(request), note)
    else:
        proposal = contributions.reject(AchievementProposal, proposal_id, _reviewer(request), note)
    return Response({"proposal": contributions.serialize_proposal(proposal)})


# --- Evidence contributions ------------------------------------------------------------------

@api_view(["POST"])
@permission_classes([ReadOnlyOrAuthenticated])
@throttle_classes([WriteThrottle])
def evidence_create(request, achievement_id):
    achievement = get_object_or_404(catalog.published(), pk=achievement_id)
    data = _valid(s.EvidenceSerializer, request.data, achievement=achievement)
    contributor = data.pop("contributor_name")
    if _dry_run(request):
        return Response({"dry_run": True, **contributions.evidence_preview(achievement, data)})
    contribution = contributions.create_evidence(achievement, data, contributor, _origin(request))
    return Response({"contribution": contributions.serialize_evidence(contribution)}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def evidence_list(request):
    if not IsModerator().has_permission(request, None):
        return Response({"error": IsModerator.message}, status=status.HTTP_403_FORBIDDEN)
    items = EvidenceContribution.objects.select_related("achievement")
    if request.query_params.get("status") in ModerationStatus.values:
        items = items.filter(status=request.query_params["status"])
    return Response({"contributions": [contributions.serialize_evidence(c) for c in items[:200]]})


@api_view(["GET"])
def evidence_detail(request, contribution_id):
    c = get_object_or_404(EvidenceContribution.objects.select_related("achievement"), pk=contribution_id)
    return Response({"contribution": contributions.serialize_evidence(c, public=not _trusted(request))})


@api_view(["POST"])
@permission_classes([IsModerator])
def evidence_moderate(request, contribution_id, action):
    note = _valid(s.ModerationSerializer, request.data)["note"]
    get_object_or_404(EvidenceContribution, pk=contribution_id)
    if action == "approve":
        c = contributions.approve_evidence(contribution_id, _reviewer(request), note)
    else:
        c = contributions.reject(EvidenceContribution, contribution_id, _reviewer(request), note)
    return Response({"contribution": contributions.serialize_evidence(c)})
