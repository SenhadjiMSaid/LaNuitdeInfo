from rest_framework import serializers

from . import store

YEAR_MIN, YEAR_MAX = 2026, 2046
# Field order of the records in museum_database.json.
FIELD_ORDER = ("title", "year", "domain", "room_id", "problem", "description", "solution", "impact",
               "real_world_inspiration", "reality_status", "historical_perspective", "tags",
               "image_prompt", "sources")


def _text(min_length, max_length, required=True):
    if required:
        return serializers.CharField(min_length=min_length, max_length=max_length)
    return serializers.CharField(max_length=max_length, required=False, allow_blank=True, default="")


class AchievementSerializer(serializers.Serializer):
    """Validates a new achievement. The `id` is assigned by the server."""

    title = _text(3, 80)
    year = serializers.IntegerField(min_value=YEAR_MIN, max_value=YEAR_MAX)
    domain = serializers.CharField(max_length=30)
    room_id = serializers.CharField(max_length=30)
    problem = _text(10, 300)
    description = _text(10, 300)
    solution = _text(10, 300)
    impact = _text(10, 300)
    real_world_inspiration = _text(0, 250, required=False)
    reality_status = serializers.ChoiceField(choices=store.REALITY_STATUSES, default="future_scenario")
    historical_perspective = _text(0, 250, required=False)
    tags = serializers.ListField(child=serializers.CharField(min_length=2, max_length=30), min_length=1, max_length=5)
    image_prompt = _text(0, 250, required=False)
    sources = serializers.ListField(child=serializers.URLField(max_length=300), max_length=5, required=False, default=list)

    def validate_domain(self, value):
        ids = store.domain_ids()
        if value not in ids:
            raise serializers.ValidationError(f"Unknown domain. Valid domains: {', '.join(ids)}.")
        return value

    def validate_room_id(self, value):
        ids = store.room_ids()
        if value not in ids:
            raise serializers.ValidationError(f"Unknown room. Valid rooms: {', '.join(ids)}.")
        return value

    def validate_title(self, value):
        if store.title_exists(value):
            raise serializers.ValidationError("An achievement with this title already exists.")
        return value

    def validate(self, attrs):
        if attrs["reality_status"] == "existing" and not attrs.get("sources"):
            raise serializers.ValidationError({"sources": "An 'existing' achievement needs at least one source URL."})
        return attrs

    def to_record(self) -> dict:
        """The validated fields in the dataset's field order (without the id)."""
        return {k: self.validated_data[k] for k in FIELD_ORDER}
