from django.urls import path

from . import views

urlpatterns = [
    path("overview/", views.overview, name="mcp_test_overview"),
    path("achievements/", views.achievements, name="mcp_test_achievements"),
    path("achievements/search/", views.search, name="mcp_test_search"),
    path("achievements/<slug:achievement_id>/", views.achievement_detail, name="mcp_test_achievement_detail"),
]
