"""Moderated contributions: achievement proposals and evidence on existing achievements.

Nothing here publishes on its own: proposals and contributions are stored as "pending",
apart from the published content, and only `approve_*` (staff only) changes the museum.
"""

import re

from django.db import transaction
from django.utils import timezone

from ..models import (Achievement, AchievementProposal, EvidenceContribution, ModerationStatus, RealityStatus)
from ..text import normalize, similarity, tokens
from . import verification
from .catalog import REALITY_LABELS, card

CONTENT_FIELDS = ("title", "year", "domain", "room", "problem", "description", "solution", "impact",
                  "real_world_inspiration", "reality_status", "historical_perspective", "tags",
                  "image_prompt", "sources")
DUPLICATE_WARNING = 0.3


class Conflict(Exception):
    """The request clashes with existing data (duplicate, stale contribution, already reviewed)."""


def title_key(title: str) -> str:
    return " ".join(normalize(title).split())


def _content_tokens(fields: dict) -> set[str]:
    return set(tokens(" ".join(str(fields.get(k, "")) for k in ("problem", "description", "solution"))))


def find_duplicates(fields: dict, exclude_proposal=None) -> list[dict]:
    """Published achievements and pending proposals that look like `fields`, most similar first."""
    title_tokens, content = set(tokens(fields["title"])), _content_tokens(fields)
    key = title_key(fields["title"])
    candidates = [("achievement", a.id, a.title, a) for a in Achievement.objects.all()]
    pending = AchievementProposal.objects.filter(status=ModerationStatus.PENDING)
    if exclude_proposal is not None:
        pending = pending.exclude(pk=exclude_proposal.pk)
    candidates += [("pending_proposal", str(p.id), p.title, p) for p in pending]

    found = []
    for kind, ident, title, obj in candidates:
        other = {k: getattr(obj, k) for k in ("problem", "description", "solution")}
        title_sim = 1.0 if title_key(title) == key else similarity(title_tokens, set(tokens(title)))
        content_sim = similarity(content, _content_tokens(other))
        score = round(max(title_sim, 0.5 * title_sim + 0.5 * content_sim, content_sim), 2)
        if score >= DUPLICATE_WARNING:
            found.append({"kind": kind, "id": ident, "title": title, "similarity": score,
                          "same_title": title_key(title) == key,
                          "shared_terms": sorted((title_tokens | content) & (set(tokens(title)) | _content_tokens(other)))[:12]})
    return sorted(found, key=lambda d: -d["similarity"])[:5]


def proposal_preview(fields: dict) -> dict:
    """What would be stored, plus duplicate analysis. Raises Conflict on an exact duplicate title."""
    duplicates = find_duplicates(fields)
    exact = [d for d in duplicates if d["same_title"]]
    if exact:
        where = "published achievement" if exact[0]["kind"] == "achievement" else "pending proposal"
        raise Conflict(f"A {where} already has this title ({exact[0]['id']}: {exact[0]['title']}).")
    return {
        "status": ModerationStatus.PENDING,
        "achievement": _content_dict(fields),
        "possible_duplicates": duplicates,
        "will_be_published": False,
        "moderation_note": "The proposal will be stored as 'pending'. Museum staff review it before anything is published.",
    }


def _content_dict(fields: dict) -> dict:
    data = {k: fields[k] for k in CONTENT_FIELDS}
    data["domain"] = {"id": fields["domain"].id, "name": fields["domain"].name}
    data["room"] = {"id": fields["room"].id, "name": fields["room"].name}
    data["reality_label"] = REALITY_LABELS[fields["reality_status"]]
    return data


@transaction.atomic
def create_proposal(fields: dict, contributor_name: str, submitted_via: str) -> AchievementProposal:
    preview = proposal_preview(fields)
    proposal = AchievementProposal.objects.create(
        **{k: fields[k] for k in CONTENT_FIELDS}, contributor_name=contributor_name,
        submitted_via=submitted_via, possible_duplicates=preview["possible_duplicates"])
    verification.request_checks(proposal)
    return proposal


def serialize_proposal(p: AchievementProposal, public: bool = False) -> dict:
    """Full record for staff and the MCP service; `public` keeps only the status (no names, no draft)."""
    if public:
        return {"id": str(p.id), "status": p.status, "title": p.title, "reviewer_note": p.reviewer_note,
                "reviewed_at": p.reviewed_at.isoformat() if p.reviewed_at else None,
                "published_achievement_id": p.published_achievement_id, "created_at": p.created_at.isoformat()}
    return {
        "id": str(p.id),
        "status": p.status,
        "achievement": _content_dict({k: getattr(p, k) for k in CONTENT_FIELDS}),
        "possible_duplicates": p.possible_duplicates,
        "contributor_name": p.contributor_name,
        "submitted_via": p.submitted_via,
        "verification_status": p.verification_status,
        "verification_reports": p.verification_reports,
        "reviewer_note": p.reviewer_note,
        "reviewed_at": p.reviewed_at.isoformat() if p.reviewed_at else None,
        "published_achievement_id": p.published_achievement_id,
        "created_at": p.created_at.isoformat(),
    }


def _next_achievement_id() -> str:
    numbers = [int(m.group(1)) for i in Achievement.objects.values_list("id", flat=True)
               if (m := re.fullmatch(r"ach-(\d+)", i))]
    return f"ach-{max(numbers, default=0) + 1:03d}"


def _review(obj, status: str, reviewer: str, note: str) -> None:
    obj.status, obj.reviewed_by, obj.reviewer_note, obj.reviewed_at = status, reviewer, note, timezone.now()


@transaction.atomic
def approve_proposal(proposal_id, reviewer: str, note: str = "") -> AchievementProposal:
    proposal = AchievementProposal.objects.select_for_update().get(pk=proposal_id)
    if proposal.status != ModerationStatus.PENDING:
        raise Conflict(f"This proposal is already {proposal.status}.")
    if any(title_key(t) == title_key(proposal.title) for t in Achievement.objects.values_list("title", flat=True)):
        raise Conflict("A published achievement already has this title. Reject the proposal or edit its title.")
    achievement = Achievement.objects.create(id=_next_achievement_id(),
                                             **{k: getattr(proposal, k) for k in CONTENT_FIELDS})
    proposal.published_achievement = achievement
    _review(proposal, ModerationStatus.APPROVED, reviewer, note)
    proposal.save()
    return proposal


@transaction.atomic
def reject(model, obj_id, reviewer: str, note: str):
    obj = model.objects.select_for_update().get(pk=obj_id)
    if obj.status != ModerationStatus.PENDING:
        raise Conflict(f"This item is already {obj.status}.")
    _review(obj, ModerationStatus.REJECTED, reviewer, note)
    obj.save()
    return obj


# --- Evidence on existing achievements --------------------------------------------------

def current_value(achievement: Achievement, field: str):
    return list(getattr(achievement, field)) if field in ("tags", "sources") else getattr(achievement, field)


def evidence_change(achievement: Achievement, kind: str, field: str, proposed, supporting_sources: list[str]) -> dict:
    """The exact change an approval would apply: {field: (before, after)}."""
    if kind == EvidenceContribution.Kind.REFERENCE:
        before = list(achievement.sources)
        return {"sources": (before, before + [u for u in proposed if u not in before])}
    changes = {field: (current_value(achievement, field), proposed)}
    if kind == EvidenceContribution.Kind.REALITY_STATUS:
        before = list(achievement.sources)
        added = [u for u in supporting_sources if u not in before]
        if added:
            changes["sources"] = (before, before + added)
    return changes


def evidence_preview(achievement: Achievement, data: dict) -> dict:
    duplicate = EvidenceContribution.objects.filter(
        achievement=achievement, field=data["field"], status=ModerationStatus.PENDING,
        proposed_value=data["proposed_value"]).first()
    if duplicate:
        raise Conflict(f"An identical contribution is already pending ({duplicate.id}).")
    changes = evidence_change(achievement, data["kind"], data["field"], data["proposed_value"],
                              data["supporting_sources"])
    notes = []
    if data["kind"] == EvidenceContribution.Kind.REALITY_STATUS:
        notes.append(f"Statut proposé : {REALITY_LABELS[achievement.reality_status]} → "
                     f"{REALITY_LABELS[data['proposed_value']]}.")
        if data["proposed_value"] == RealityStatus.EXISTING:
            notes.append("Passer en « existing » affirme qu'il s'agit d'un fait réel : les sources seront vérifiées.")
    return {
        "status": ModerationStatus.PENDING,
        "achievement": card(achievement),
        "kind": data["kind"],
        "field": data["field"],
        "changes": [{"field": f, "original_value": b, "proposed_value": a} for f, (b, a) in changes.items()],
        "explanation": data["explanation"],
        "supporting_sources": data["supporting_sources"],
        "will_be_applied": False,
        "notes": notes,
        "moderation_note": "Stored as 'pending' next to the original. Museum staff review it before anything changes.",
    }


@transaction.atomic
def create_evidence(achievement: Achievement, data: dict, contributor_name: str, submitted_via: str):
    evidence_preview(achievement, data)  # duplicate check inside the transaction
    contribution = EvidenceContribution.objects.create(
        achievement=achievement, kind=data["kind"], field=data["field"],
        original_value=current_value(achievement, data["field"]), proposed_value=data["proposed_value"],
        explanation=data["explanation"], supporting_sources=data["supporting_sources"],
        contributor_name=contributor_name, submitted_via=submitted_via)
    verification.request_checks(contribution)
    return contribution


def serialize_evidence(c: EvidenceContribution, public: bool = False) -> dict:
    """Full record for staff and the MCP service; `public` keeps only the status (no names, no draft)."""
    if public:
        return {"id": str(c.id), "status": c.status, "achievement_id": c.achievement_id, "kind": c.kind,
                "reviewer_note": c.reviewer_note, "reviewed_at": c.reviewed_at.isoformat() if c.reviewed_at else None,
                "applied_at": c.applied_at.isoformat() if c.applied_at else None, "created_at": c.created_at.isoformat()}
    return {
        "id": str(c.id),
        "status": c.status,
        "achievement_id": c.achievement_id,
        "achievement_title": c.achievement.title,
        "kind": c.kind,
        "field": c.field,
        "original_value": c.original_value,
        "proposed_value": c.proposed_value,
        "explanation": c.explanation,
        "supporting_sources": c.supporting_sources,
        "contributor_name": c.contributor_name,
        "submitted_via": c.submitted_via,
        "verification_status": c.verification_status,
        "verification_reports": c.verification_reports,
        "reviewer_note": c.reviewer_note,
        "reviewed_at": c.reviewed_at.isoformat() if c.reviewed_at else None,
        "applied_at": c.applied_at.isoformat() if c.applied_at else None,
        "created_at": c.created_at.isoformat(),
    }


@transaction.atomic
def approve_evidence(contribution_id, reviewer: str, note: str = "") -> EvidenceContribution:
    c = EvidenceContribution.objects.select_for_update().select_related("achievement").get(pk=contribution_id)
    if c.status != ModerationStatus.PENDING:
        raise Conflict(f"This contribution is already {c.status}.")
    achievement = c.achievement
    if current_value(achievement, c.field) != c.original_value:
        raise Conflict("The achievement changed since this contribution was submitted. "
                       "Reject it, or ask for a new contribution based on the current text.")
    changes = evidence_change(achievement, c.kind, c.field, c.proposed_value, c.supporting_sources)
    for field, (_, after) in changes.items():
        setattr(achievement, field, after)
    if achievement.reality_status == RealityStatus.EXISTING and not achievement.sources:
        raise Conflict("An 'existing' achievement needs at least one source.")
    achievement.save()
    c.applied_at = timezone.now()
    _review(c, ModerationStatus.APPROVED, reviewer, note)
    c.save()
    return c
