"""Data models of the Musée 2046 MCP backend.

Published content: Room, Domain, Achievement (loaded from data/museum_database.json by
`manage.py load_museum`).
Visitor/AI creations: Visit (+ VisitStop), Activity (+ ActivityQuestion, ActivityAttempt).
Moderated contributions: AchievementProposal, EvidenceContribution. They never change the
published content until a staff member approves them.
"""

import secrets
import uuid

from django.db import models


class RealityStatus(models.TextChoices):
    # Same labels as the website's status badges.
    EXISTING = "existing", "Réalité 2026"
    IN_DEVELOPMENT = "in_development", "En développement"
    FUTURE_SCENARIO = "future_scenario", "Scénario imaginé"


class ModerationStatus(models.TextChoices):
    PENDING = "pending", "En attente"
    APPROVED = "approved", "Approuvée"
    REJECTED = "rejected", "Refusée"


class VerificationStatus(models.TextChoices):
    """Filled later by automatic checkers (DocAgent, Info ou intox). Informational only."""
    NOT_CHECKED = "not_checked", "Non vérifiée"
    SUPPORTED = "supported", "Sources concordantes"
    DISPUTED = "disputed", "Contestée"
    INCONCLUSIVE = "inconclusive", "Non concluant"


YEAR_MIN, YEAR_MAX = 2026, 2046


def new_edit_key() -> str:
    return secrets.token_urlsafe(24)


class Room(models.Model):
    id = models.SlugField(primary_key=True, max_length=30)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.name


class Domain(models.Model):
    id = models.SlugField(primary_key=True, max_length=30)
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class AchievementContent(models.Model):
    """The museum schema of an achievement, shared by published achievements and proposals."""

    title = models.CharField(max_length=80)
    year = models.PositiveSmallIntegerField()
    domain = models.ForeignKey(Domain, on_delete=models.PROTECT, related_name="+")
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="+")
    problem = models.TextField()
    description = models.TextField()
    solution = models.TextField()
    impact = models.TextField()
    real_world_inspiration = models.TextField(blank=True)
    reality_status = models.CharField(max_length=20, choices=RealityStatus.choices)
    historical_perspective = models.TextField(blank=True)
    tags = models.JSONField(default=list)
    image_prompt = models.TextField(blank=True)
    sources = models.JSONField(default=list)

    class Meta:
        abstract = True


class Achievement(AchievementContent):
    id = models.SlugField(primary_key=True, max_length=30)
    domain = models.ForeignKey(Domain, on_delete=models.PROTECT, related_name="achievements")
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="achievements")
    # Illustration served by the website (path like "/images/achievements/ach-001.webp"); empty = placeholder.
    image = models.CharField(max_length=200, blank=True)
    image_alt = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["year", "id"]

    def __str__(self):
        return f"{self.id} – {self.title}"


# --- Personalized visits -------------------------------------------------------------

class Visit(models.Model):
    class Audience(models.TextChoices):
        CHILDREN = "children", "Enfants"
        TEENS = "teens", "Adolescents"
        ADULTS = "adults", "Adultes"
        FAMILIES = "families", "Familles"
        STUDENTS = "students", "Étudiants"
        EXPERTS = "experts", "Spécialistes"

    class Level(models.TextChoices):
        BEGINNER = "beginner", "Débutant"
        INTERMEDIATE = "intermediate", "Intermédiaire"
        ADVANCED = "advanced", "Avancé"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=120)
    audience = models.CharField(max_length=20, choices=Audience.choices, default=Audience.ADULTS)
    knowledge_level = models.CharField(max_length=20, choices=Level.choices, default=Level.BEGINNER)
    available_minutes = models.PositiveSmallIntegerField()
    interests = models.JSONField(default=list, blank=True)
    preferred_domains = models.JSONField(default=list, blank=True)
    reality_statuses = models.JSONField(default=list, blank=True)
    edit_key = models.CharField(max_length=64, default=new_edit_key, editable=False)
    created_via = models.CharField(max_length=20, default="api")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class VisitStop(models.Model):
    visit = models.ForeignKey(Visit, on_delete=models.CASCADE, related_name="stops")
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name="+")
    position = models.PositiveSmallIntegerField()
    duration_minutes = models.PositiveSmallIntegerField()
    reason = models.CharField(max_length=300, blank=True)
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["position", "id"]


# --- Educational activities ----------------------------------------------------------

class Activity(models.Model):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Facile"
        MEDIUM = "medium", "Moyen"
        HARD = "hard", "Difficile"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    audience = models.CharField(max_length=20, choices=Visit.Audience.choices)
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices)
    learning_objectives = models.JSONField(default=list)
    achievements = models.ManyToManyField(Achievement, related_name="+")
    edit_key = models.CharField(max_length=64, default=new_edit_key, editable=False)
    created_via = models.CharField(max_length=20, default="api")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "activities"

    def __str__(self):
        return self.title


class ActivityQuestion(models.Model):
    class Kind(models.TextChoices):
        SINGLE = "single_choice", "Choix unique"
        MULTIPLE = "multiple_choice", "Choix multiples"
        TRUE_FALSE = "true_false", "Vrai ou faux"

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="questions")
    position = models.PositiveSmallIntegerField()
    kind = models.CharField(max_length=20, choices=Kind.choices)
    prompt = models.TextField()
    choices = models.JSONField()
    correct_choices = models.JSONField()
    explanation = models.TextField()
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name="+")
    supporting_field = models.CharField(max_length=30)
    source_urls = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["position", "id"]


class ActivityAttempt(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="attempts")
    answers = models.JSONField()
    score = models.PositiveSmallIntegerField()
    max_score = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


# --- Moderated contributions ---------------------------------------------------------

class Moderated(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    status = models.CharField(max_length=10, choices=ModerationStatus.choices, default=ModerationStatus.PENDING)
    contributor_name = models.CharField(max_length=80, blank=True)
    submitted_via = models.CharField(max_length=20, default="api")
    reviewer_note = models.TextField(blank=True)
    reviewed_by = models.CharField(max_length=150, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    # Reserved for automatic fact-checking (DocAgent, Info ou intox). Never decides on its own.
    verification_status = models.CharField(max_length=20, choices=VerificationStatus.choices,
                                           default=VerificationStatus.NOT_CHECKED)
    verification_reports = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class AchievementProposal(Moderated, AchievementContent):
    """A visitor's proposed achievement. Published as a new Achievement only after approval."""

    possible_duplicates = models.JSONField(default=list, blank=True)
    published_achievement = models.ForeignKey(Achievement, null=True, blank=True, on_delete=models.SET_NULL,
                                              related_name="+")

    class Meta(Moderated.Meta):
        pass

    def __str__(self):
        return f"[{self.status}] {self.title}"


class EvidenceContribution(Moderated):
    """A suggested improvement of a published achievement, kept apart from it until approved."""

    class Kind(models.TextChoices):
        REFERENCE = "reference", "Nouvelle référence"
        CORRECTION = "correction", "Correction factuelle"
        UPDATE = "update", "Information mise à jour"
        REALITY_STATUS = "reality_status", "Changement de statut de réalité"

    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name="contributions")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    field = models.CharField(max_length=30)
    original_value = models.JSONField()
    proposed_value = models.JSONField()
    explanation = models.TextField()
    supporting_sources = models.JSONField(default=list, blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)

    class Meta(Moderated.Meta):
        pass

    def __str__(self):
        return f"[{self.status}] {self.kind} {self.achievement_id}.{self.field}"


class MuseumInfo(models.Model):
    """The museum's presentation (name, intro story, disclaimer): one row, loaded with the dataset."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    data = models.JSONField(default=dict)

    def __str__(self):
        return self.data.get("name", "Musée 2046")

    @classmethod
    def current(cls) -> dict:
        info = cls.objects.filter(pk=1).first()
        return info.data if info else {}
