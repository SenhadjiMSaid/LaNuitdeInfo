"""Sérialisation des données JSON sans modèles SQL."""

from rest_framework import serializers

REALITY_LABELS = {
    'existing': 'Fait réel',
    'in_development': 'Inspiré de recherches en cours',
    'future_scenario': 'Scénario imaginé',
}


class MuseumSerializer(serializers.Serializer):
    name = serializers.CharField()
    perspective_year = serializers.IntegerField()
    start_year = serializers.IntegerField()
    end_year = serializers.IntegerField()
    description = serializers.CharField()
    disclaimer = serializers.CharField()
    facts_checked_on = serializers.CharField()


class DomainSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    achievements_count = serializers.IntegerField()


class RoomSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    description = serializers.CharField()
    order = serializers.IntegerField()
    achievements_count = serializers.IntegerField()


class AchievementSerializer(serializers.Serializer):
    id = serializers.CharField()
    title = serializers.CharField()
    year = serializers.IntegerField()
    domain = serializers.CharField()
    room_id = serializers.CharField()
    problem = serializers.CharField()
    description = serializers.CharField()
    solution = serializers.CharField()
    impact = serializers.CharField()
    real_world_inspiration = serializers.CharField()
    reality_status = serializers.CharField()
    reality_label = serializers.SerializerMethodField()
    historical_perspective = serializers.CharField()
    tags = serializers.ListField(child=serializers.CharField())
    image_prompt = serializers.CharField()
    image_url = serializers.SerializerMethodField()
    sources = serializers.ListField(child=serializers.CharField())

    def get_reality_label(self, obj):
        return REALITY_LABELS[obj['reality_status']]

    def get_image_url(self, obj):
        return None


class TourStepSerializer(serializers.Serializer):
    step_order = serializers.IntegerField()
    achievement_id = serializers.CharField()
    title = serializers.CharField()
    year = serializers.IntegerField()
    description = serializers.CharField()
    historical_perspective = serializers.CharField()
    reality_status = serializers.CharField()
    reality_label = serializers.CharField()


class TourSerializer(serializers.Serializer):
    id = serializers.CharField()
    title = serializers.CharField()
    description = serializers.CharField()
    room_id = serializers.CharField()
    total_steps = serializers.IntegerField()
    estimated_duration_minutes = serializers.IntegerField()
    steps = TourStepSerializer(many=True)
