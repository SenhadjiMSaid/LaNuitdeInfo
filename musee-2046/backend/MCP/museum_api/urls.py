from django.urls import path

from . import views

urlpatterns = [
    path("overview/", views.overview, name="overview"),
    path("exhibition/", views.exhibition, name="exhibition"),
    path("achievements/", views.achievements, name="achievements"),
    path("achievements/compare/", views.compare, name="compare"),
    path("achievements/<slug:achievement_id>/", views.achievement_detail, name="achievement_detail"),
    path("achievements/<slug:achievement_id>/contributions/", views.evidence_create, name="evidence_create"),
    path("graph/", views.knowledge_graph, name="graph"),

    path("visits/", views.visit_create, name="visit_create"),
    path("visits/<uuid:visit_id>/", views.visit_detail, name="visit_detail"),
    path("visits/<uuid:visit_id>/stops/", views.visit_stops, name="visit_stops"),
    path("visits/<uuid:visit_id>/stops/<int:stop_id>/", views.visit_stop_detail, name="visit_stop_detail"),
    path("visits/<uuid:visit_id>/reorder/", views.visit_reorder, name="visit_reorder"),

    path("activities/", views.activity_create, name="activity_create"),
    path("activities/<uuid:activity_id>/", views.activity_detail, name="activity_detail"),
    path("activities/<uuid:activity_id>/submit/", views.activity_submit, name="activity_submit"),

    path("proposals/", views.proposals, name="proposals"),
    path("proposals/<uuid:proposal_id>/", views.proposal_detail, name="proposal_detail"),
    path("proposals/<uuid:proposal_id>/approve/", views.proposal_moderate, {"action": "approve"}, name="proposal_approve"),
    path("proposals/<uuid:proposal_id>/reject/", views.proposal_moderate, {"action": "reject"}, name="proposal_reject"),

    path("contributions/", views.evidence_list, name="evidence_list"),
    path("contributions/<uuid:contribution_id>/", views.evidence_detail, name="evidence_detail"),
    path("contributions/<uuid:contribution_id>/approve/", views.evidence_moderate, {"action": "approve"},
         name="evidence_approve"),
    path("contributions/<uuid:contribution_id>/reject/", views.evidence_moderate, {"action": "reject"},
         name="evidence_reject"),
]
