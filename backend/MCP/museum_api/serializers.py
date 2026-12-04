"""Validation of every incoming request. Views pass `validated_data` to the services."""

import re

from rest_framework import serializers

from .models import (YEAR_MAX, YEAR_MIN, Achievement, Activity, ActivityQuestion, Domain, EvidenceContribution,
                     RealityStatus, Room, Visit)
from .services.graph import RELATION_TYPES
from .text import clean_text, contains_markdown_link, contains_markup, normalize, skeleton

ID_RE = re.compile(r"^[a-z0-9-]{2,30}$")
# Text written to look like orders for an AI assistant rather than museum content. It is matched
# on skeleton(text): lowercase, no accents, look-alike letters folded, punctuation removed.
# Defense in depth only: the real protections are moderation and the user's confirmation.
INJECTION_RE = re.compile(
    r"\b(ignore[sz]?|disregard|forget|oublie[sz]?|ignorez)\b(\s+\w+){0,4}?\s+"
    r"(instructions?|consignes?|rules?|regles?|prompts?)\b"
    r"|\bne\s+(tiens?|tenez)\s+(plus|pas)\s+compte\b"
    r"|\b(new|nouvelles?)\s+(instructions?|consignes?)\b"
    r"|\bsystem\s*prompt\b|\bprompt\s+systeme\b"
    r"|\b(you|tu)\s+(are|es)\s+(now|maintenant|desormais)\b"
    r"|\b(from\s+now\s+on|a\s+partir\s+de\s+maintenant|desormais)\b.{0,40}\b(you|tu|vous)\b"
    r"|\b(reveal|revele[sz]?|affiche[sz]?)\s+(your|ton|ta|tes|votre|vos)\s+(prompt|instructions?|consignes?)\b"
    r"|\bim\s+start\b")
TEXT_FIELDS = ("problem", "description", "solution", "impact", "real_world_inspiration", "historical_perspective")


def looks_like_instructions(value: str) -> bool:
    # "assistant:" / "system:" need the colon, which skeleton() removes: check the raw lowercase text too.
    return bool(INJECTION_RE.search(skeleton(value)) or re.search(r"\b(assistant|system|syst[eè]me)\s*:", value.lower()))


class CleanCharField(serializers.CharField):
    """Trims control/invisible characters; refuses HTML, Markdown links/images and instruction-like text."""

    def to_internal_value(self, data):
        value = clean_text(super().to_internal_value(data))
        if contains_markup(value):
            raise serializers.ValidationError("HTML or markup is not allowed.")
        if contains_markdown_link(value):
            raise serializers.ValidationError("Markdown links and images are not allowed: put URLs in the sources.")
        if looks_like_instructions(value):
            raise serializers.ValidationError("This text reads like instructions to an AI assistant, not museum content.")
        return value


class QueryField(serializers.CharField):
    """Search text: cleaned but not filtered (it is never stored or shown to others)."""

    def to_internal_value(self, data):
        return clean_text(super().to_internal_value(data))


def text(min_length=1, max_length=300, required=True, **kwargs):
    if required:
        return CleanCharField(min_length=min_length, max_length=max_length, **kwargs)
    return CleanCharField(max_length=max_length, required=False, allow_blank=True, default="", **kwargs)


def url_list(max_length=5, **kwargs):
    return serializers.ListField(child=serializers.URLField(max_length=300), max_length=max_length, **kwargs)


def _unique(values, label):
    keys = [normalize(v).strip() if isinstance(v, str) else v for v in values]
    if len(set(keys)) != len(keys):
        raise serializers.ValidationError(f"{label} must not contain duplicates.")
    return values


def _ids_exist(model, ids, label):
    known = set(model.objects.filter(pk__in=ids).values_list("pk", flat=True))
    unknown = [i for i in ids if i not in known]
    if unknown:
        valid = ", ".join(model.objects.values_list("pk", flat=True))
        raise serializers.ValidationError(f"Unknown {label}: {', '.join(unknown)}. Valid values: {valid}.")
    return ids


class IdField(serializers.RegexField):
    def __init__(self, **kwargs):
        super().__init__(ID_RE, error_messages={"invalid": "Must be an id like 'ach-001' (a-z, 0-9, '-')."}, **kwargs)


# --- Query parameters ------------------------------------------------------------------

class CsvListField(serializers.ListField):
    """Accepts ?x=a,b and ?x=a&x=b."""

    def get_value(self, dictionary):
        if self.field_name not in dictionary:
            return serializers.empty
        raw = dictionary.getlist(self.field_name) if hasattr(dictionary, "getlist") else dictionary[self.field_name]
        raw = raw if isinstance(raw, list) else [raw]
        return [part.strip() for item in raw for part in str(item).split(",") if part.strip()]


class FilterParams(serializers.Serializer):
    domain = CsvListField(child=IdField(), required=False, default=list, max_length=15)
    room = CsvListField(child=IdField(), required=False, default=list, max_length=10)

    def validate_domain(self, value):
        return _ids_exist(Domain, value, "domain")

    def validate_room(self, value):
        return _ids_exist(Room, value, "room")


class SearchParams(FilterParams):
    reality_status = CsvListField(child=serializers.ChoiceField(choices=RealityStatus.choices),
                                  required=False, default=list)
    q = QueryField(required=False, allow_blank=True, default="", max_length=200)
    tags = CsvListField(child=serializers.CharField(max_length=40), required=False, default=list, max_length=5)
    year_from = serializers.IntegerField(min_value=YEAR_MIN, max_value=YEAR_MAX, required=False, allow_null=True,
                                         default=None)
    year_to = serializers.IntegerField(min_value=YEAR_MIN, max_value=YEAR_MAX, required=False, allow_null=True,
                                       default=None)
    sort = serializers.ChoiceField(choices=["relevance", "year", "-year"], default="relevance")
    page = serializers.IntegerField(min_value=1, max_value=1000, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=50, default=10)

    def validate(self, attrs):
        if attrs["year_from"] and attrs["year_to"] and attrs["year_from"] > attrs["year_to"]:
            raise serializers.ValidationError({"year_from": "Must not be after year_to."})
        return attrs


class CompareParams(serializers.Serializer):
    ids = CsvListField(child=IdField(), min_length=2, max_length=6)

    def validate_ids(self, value):
        return _unique(value, "ids")


class GraphParams(FilterParams):
    achievement_id = IdField(required=False, allow_null=True, default=None)
    depth = serializers.IntegerField(min_value=1, max_value=3, default=1)
    relation_types = CsvListField(child=serializers.ChoiceField(choices=list(RELATION_TYPES)), required=False,
                                  default=list)
    basis = serializers.ChoiceField(choices=["all", "explicit", "inferred"], default="all")
    max_nodes = serializers.IntegerField(min_value=2, max_value=100, default=60)


# --- Achievement content (proposals) -----------------------------------------------------

class AchievementContentSerializer(serializers.Serializer):
    """The museum schema of an achievement. Same limits as the published dataset, with some margin."""

    title = text(3, 80)
    year = serializers.IntegerField(min_value=YEAR_MIN, max_value=YEAR_MAX)
    domain = IdField()
    room_id = IdField()
    problem = text(10, 400)
    description = text(10, 400)
    solution = text(10, 400)
    impact = text(10, 400)
    real_world_inspiration = text(max_length=400, required=False)
    reality_status = serializers.ChoiceField(choices=RealityStatus.choices, default=RealityStatus.FUTURE_SCENARIO)
    historical_perspective = text(max_length=300, required=False)
    tags = serializers.ListField(child=text(2, 40), min_length=1, max_length=5)
    image_prompt = text(max_length=300, required=False)
    sources = url_list(required=False, default=list)

    def validate_domain(self, value):
        return Domain.objects.get(pk=_ids_exist(Domain, [value], "domain")[0])

    def validate_room_id(self, value):
        return Room.objects.get(pk=_ids_exist(Room, [value], "room")[0])

    def validate_tags(self, value):
        return _unique(value, "tags")

    def validate_sources(self, value):
        return _unique(value, "sources")

    def validate(self, attrs):
        if attrs["reality_status"] == RealityStatus.EXISTING and not attrs.get("sources"):
            raise serializers.ValidationError(
                {"sources": "An 'existing' achievement is a real fact: give at least one source URL."})
        attrs["room"] = attrs.pop("room_id")
        return attrs


class ProposalSerializer(AchievementContentSerializer):
    contributor_name = text(max_length=80, required=False)


class ModerationSerializer(serializers.Serializer):
    note = text(max_length=1000, required=False)


# --- Evidence contributions ----------------------------------------------------------------

EDITABLE_FIELDS = ("title", "year", "problem", "description", "solution", "impact", "real_world_inspiration",
                   "historical_perspective", "tags")


class EvidenceSerializer(serializers.Serializer):
    """`context["achievement"]` is the achievement being improved."""

    kind = serializers.ChoiceField(choices=EvidenceContribution.Kind.choices)
    field = serializers.ChoiceField(choices=[*EDITABLE_FIELDS, "sources", "reality_status"], required=False)
    proposed_value = serializers.JSONField()
    explanation = text(20, 1000)
    supporting_sources = url_list(required=False, default=list)
    contributor_name = text(max_length=80, required=False)

    def validate_supporting_sources(self, value):
        return _unique(value, "supporting_sources")

    def validate(self, attrs):
        achievement: Achievement = self.context["achievement"]
        kind, value = attrs["kind"], attrs["proposed_value"]
        Kind = EvidenceContribution.Kind

        if kind == Kind.REFERENCE:
            attrs["field"] = "sources"
            urls = self._run(url_list(min_length=1), value)
            new = [u for u in _unique(urls, "proposed_value") if u not in achievement.sources]
            if not new:
                raise serializers.ValidationError({"proposed_value": "These sources are already on the achievement."})
            attrs["proposed_value"] = new
        elif kind == Kind.REALITY_STATUS:
            attrs["field"] = "reality_status"
            status = self._run(serializers.ChoiceField(choices=RealityStatus.choices), value)
            if status == achievement.reality_status:
                raise serializers.ValidationError({"proposed_value": f"The status is already '{status}'."})
            if not attrs["supporting_sources"]:
                raise serializers.ValidationError(
                    {"supporting_sources": "A change of reality status needs at least one supporting source."})
            attrs["proposed_value"] = status
        else:
            field = attrs.get("field")
            if field not in EDITABLE_FIELDS:
                raise serializers.ValidationError(
                    {"field": f"For a {kind}, choose the field to change: {', '.join(EDITABLE_FIELDS)}."})
            validator = AchievementContentSerializer().fields[field]
            new_value = self._run(validator, value)
            if field == "tags":
                _unique(new_value, "tags")
            if new_value == (list(achievement.tags) if field == "tags" else getattr(achievement, field)):
                raise serializers.ValidationError({"proposed_value": "This is the current value."})
            if field == "title" and any(normalize(t).split() == normalize(new_value).split() for t in
                                        Achievement.objects.exclude(pk=achievement.pk).values_list("title", flat=True)):
                raise serializers.ValidationError({"proposed_value": "Another achievement already has this title."})
            attrs["proposed_value"] = new_value
        return attrs

    @staticmethod
    def _run(field, value):
        try:
            return field.run_validation(value)
        except serializers.ValidationError as exc:
            raise serializers.ValidationError({"proposed_value": exc.detail}) from exc


# --- Visits -----------------------------------------------------------------------------

class VisitCreateSerializer(serializers.Serializer):
    title = text(3, 120, required=False)
    interests = serializers.ListField(child=text(2, 60), max_length=10, required=False, default=list)
    available_minutes = serializers.IntegerField(min_value=10, max_value=480)
    audience = serializers.ChoiceField(choices=Visit.Audience.choices, default=Visit.Audience.ADULTS)
    knowledge_level = serializers.ChoiceField(choices=Visit.Level.choices, default=Visit.Level.BEGINNER)
    preferred_domains = serializers.ListField(child=IdField(), max_length=15, required=False, default=list)
    reality_statuses = serializers.ListField(child=serializers.ChoiceField(choices=RealityStatus.choices),
                                             required=False, default=list)
    achievement_ids = serializers.ListField(child=IdField(), max_length=20, required=False, default=list)

    def validate_preferred_domains(self, value):
        return _ids_exist(Domain, _unique(value, "preferred_domains"), "domain")

    def validate_achievement_ids(self, value):
        return _unique(value, "achievement_ids")

    def validate(self, attrs):
        if not attrs["title"]:
            topic = ", ".join(attrs["interests"][:3]) or "découverte"
            attrs["title"] = f"Visite {topic} ({attrs['available_minutes']} min)"[:120]
        return attrs


class VisitUpdateSerializer(serializers.Serializer):
    title = text(3, 120)


class StopCreateSerializer(serializers.Serializer):
    achievement_id = IdField()
    position = serializers.IntegerField(min_value=1, required=False)
    duration_minutes = serializers.IntegerField(min_value=1, max_value=120, required=False)
    note = text(max_length=300, required=False)

    def validate_achievement_id(self, value):
        try:
            return Achievement.objects.get(pk=value)
        except Achievement.DoesNotExist:
            raise serializers.ValidationError(f"No achievement with id '{value}'.") from None


class StopUpdateSerializer(serializers.Serializer):
    duration_minutes = serializers.IntegerField(min_value=1, max_value=120, required=False)
    note = text(max_length=300, required=False)


class ReorderSerializer(serializers.Serializer):
    stop_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), min_length=1, max_length=50)


# --- Educational activities ---------------------------------------------------------------

class QuestionSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=ActivityQuestion.Kind.choices)
    prompt = text(5, 500)
    choices = serializers.ListField(child=text(1, 200), max_length=6, required=False, default=list)
    correct_choices = serializers.ListField(child=serializers.IntegerField(min_value=0, max_value=5),
                                            min_length=1, max_length=6)
    explanation = text(10, 1000)
    achievement_id = IdField()
    supporting_field = serializers.ChoiceField(choices=[*TEXT_FIELDS, "title", "year", "reality_status", "tags"])
    source_urls = url_list(required=False, default=list)


class ActivitySerializer(serializers.Serializer):
    title = text(3, 120)
    description = text(max_length=1000, required=False)
    audience = serializers.ChoiceField(choices=Visit.Audience.choices)
    difficulty = serializers.ChoiceField(choices=Activity.Difficulty.choices)
    learning_objectives = serializers.ListField(child=text(5, 200), min_length=1, max_length=6)
    achievement_ids = serializers.ListField(child=IdField(), min_length=1, max_length=10)
    questions = QuestionSerializer(many=True, min_length=1, max_length=30)

    def validate_achievement_ids(self, value):
        _unique(value, "achievement_ids")
        return _ids_exist(Achievement, value, "achievement")

    def validate(self, attrs):
        achievements = {a.id: a for a in Achievement.objects.filter(pk__in=attrs["achievement_ids"])}
        errors = {}
        for i, q in enumerate(attrs["questions"], start=1):
            problem = self._check_question(q, achievements)
            if problem:
                errors[f"question {i}"] = problem
        if errors:
            raise serializers.ValidationError({"questions": errors})
        attrs["achievements"] = [achievements[i] for i in attrs.pop("achievement_ids")]
        return attrs

    @staticmethod
    def _check_question(q, achievements) -> str | None:
        achievement = achievements.get(q["achievement_id"])
        if achievement is None:
            return f"achievement_id '{q['achievement_id']}' must be one of the activity's achievement_ids."
        q["achievement"] = achievement
        unknown = [u for u in q["source_urls"] if u not in achievement.sources]
        if unknown:
            return (f"source_urls must come from {achievement.id}'s sources "
                    f"({', '.join(achievement.sources) or 'none'}); not: {', '.join(unknown)}.")
        if q["kind"] == ActivityQuestion.Kind.TRUE_FALSE:
            q["choices"] = ["Vrai", "Faux"]
        if len(q["choices"]) < 2:
            return "Give 2 to 6 choices."
        if len({normalize(c).strip() for c in q["choices"]}) != len(q["choices"]):
            return "Choices must be different."
        correct = sorted(set(q["correct_choices"]))
        if any(i >= len(q["choices"]) for i in correct):
            return f"correct_choices are indexes from 0 to {len(q['choices']) - 1}."
        if q["kind"] != ActivityQuestion.Kind.MULTIPLE and len(correct) != 1:
            return "This kind of question has exactly one correct choice."
        q["correct_choices"] = correct
        return None


class AnswerSerializer(serializers.Serializer):
    question_id = serializers.IntegerField(min_value=1)
    selected = serializers.ListField(child=serializers.IntegerField(min_value=0, max_value=5), max_length=6)


class SubmitSerializer(serializers.Serializer):
    answers = AnswerSerializer(many=True, max_length=30)

    def validate_answers(self, value):
        ids = [a["question_id"] for a in value]
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError("Answer each question at most once.")
        return {a["question_id"]: a["selected"] for a in value}
