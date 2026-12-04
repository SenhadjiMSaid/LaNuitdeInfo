"""Routes publiques du musée."""

from django.urls import path

from . import views

urlpatterns = [
    path('', views.IndexView.as_view()),
    path('health/', views.HealthView.as_view()),
    path('museum/', views.MuseumView.as_view()),
    path('domains/', views.DomainListView.as_view()),
    path('domains/<str:domain_id>/achievements/', views.AchievementListView.as_view()),
    path('domains/<str:domain_id>/', views.DomainDetailView.as_view()),
    path('rooms/', views.RoomListView.as_view()),
    path('rooms/<str:room_id>/achievements/', views.AchievementListView.as_view()),
    path('rooms/<str:room_id>/', views.RoomDetailView.as_view()),
    path('achievements/', views.AchievementListView.as_view()),
    path('achievements/random/', views.RandomView.as_view()),
    path('achievements/featured/', views.FeaturedView.as_view()),
    path('achievements/<str:achievement_id>/', views.AchievementDetailView.as_view()),
    path('timeline/', views.TimelineView.as_view()),
    path('search/', views.SearchView.as_view()),
    path('stats/', views.StatsView.as_view()),
    path('tours/', views.TourListView.as_view()),
    path('tours/<str:room_id>/', views.TourDetailView.as_view()),
    path('schema/', views.SchemaView.as_view()),
    path('docs/', views.DocsView.as_view()),
]
