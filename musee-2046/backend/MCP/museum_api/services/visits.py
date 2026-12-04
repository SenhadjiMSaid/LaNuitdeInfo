"""Personalized visits: deterministic itinerary planning and editing.

Planning only selects published achievements and explains each choice from the dataset
(matched interest, preferred domain, room coverage). Durations are fixed rules, not guesses
about the visitor: minutes per stop by knowledge level, adjusted for the audience.
"""

from django.db import transaction

from ..models import Achievement, Visit, VisitStop
from .catalog import _field_tokens, _score, card, frontend_url, published
from ..text import tokens

MINUTES_PER_STOP = {"beginner": 5, "intermediate": 7, "advanced": 9}
AUDIENCE_FACTOR = {"children": 0.8, "teens": 0.9, "families": 1.0, "adults": 1.0, "students": 1.1, "experts": 1.2}
ROOM_CHANGE_MINUTES = 2
MAX_STOPS = 20


def stop_minutes(level: str, audience: str) -> int:
    return max(3, round(MINUTES_PER_STOP[level] * AUDIENCE_FACTOR[audience]))


def _reasons(a: Achievement, matched_interests: list[str], preferred_domains) -> list[str]:
    reasons = []
    if matched_interests:
        reasons.append("Correspond à : " + ", ".join(matched_interests))
    if a.domain_id in preferred_domains:
        reasons.append(f"Domaine préféré : {a.domain.name}")
    return reasons


def plan(*, interests: list[str], available_minutes: int, audience: str, knowledge_level: str,
         preferred_domains: list[str], reality_statuses: list[str], achievement_ids: list[str]) -> dict:
    """Choose and order stops. Returns the plan without saving it."""
    per_stop = stop_minutes(knowledge_level, audience)
    candidates = [a for a in published() if not reality_statuses or a.reality_status in reality_statuses]
    unmatched = []

    if achievement_ids:  # explicit choice, kept in the given order of preference
        by_id = {a.id: a for a in published().filter(id__in=achievement_ids)}
        missing = [i for i in achievement_ids if i not in by_id]
        if missing:
            raise LookupError(f"Unknown achievement id(s): {', '.join(missing)}.")
        ranked = [(by_id[i], ["Choisie explicitement"]) for i in achievement_ids]
    else:
        interest_terms = {i: tokens(i) for i in interests}
        unmatched = [i for i, t in interest_terms.items() if not t]
        scored = []
        matched_any = set()
        for a in candidates:
            index = _field_tokens(a)
            score, matched = 0.0, []
            for interest, terms in interest_terms.items():
                s, _, n = _score(index, terms) if terms else (0, None, 0)
                if terms and n == len(terms):
                    score += s
                    matched.append(interest)
                    matched_any.add(interest)
            if a.domain_id in preferred_domains:
                score += 6
            if score > 0 or (not interests and not preferred_domains):
                scored.append((score, a, _reasons(a, matched, preferred_domains)))
        unmatched += [i for i in interest_terms if interest_terms[i] and i not in matched_any]
        scored.sort(key=lambda s: (-s[0], s[1].year, s[1].id))
        if not interests and not preferred_domains:
            scored = _one_per_room_first(scored)
        ranked = [(a, reasons or ["Découverte : une fiche par salle"]) for _, a, reasons in scored]

    chosen, skipped, used = [], [], 0
    for a, reasons in ranked:
        rooms = {c[0].room_id for c in chosen}
        extra = per_stop + (ROOM_CHANGE_MINUTES if chosen and a.room_id not in rooms else 0)
        if len(chosen) >= MAX_STOPS:
            skipped.append((a, f"limite de {MAX_STOPS} étapes atteinte"))
        elif used + extra > available_minutes:
            skipped.append((a, "pas assez de temps"))
        else:
            chosen.append((a, reasons))
            used += extra

    # Walk the rooms in museum order, then by year inside a room.
    chosen.sort(key=lambda c: (c[0].room.order, c[0].year, c[0].id))
    stops = [{"achievement": a, "duration_minutes": per_stop, "reason": " · ".join(reasons)[:300]}
             for a, reasons in chosen]
    # Only explicitly requested achievements are reported: automatic candidates are just suggestions.
    skipped_requested = [{"id": a.id, "title": a.title, "reason": why} for a, why in skipped] if achievement_ids else []
    return {"stops": stops, "unmatched_interests": unmatched, "minutes_per_stop": per_stop,
            "skipped_achievements": skipped_requested}


def _one_per_room_first(scored):
    """Without preferences: alternate rooms so a short visit still covers the whole museum."""
    seen, first, rest = set(), [], []
    for item in sorted(scored, key=lambda s: (s[1].room.order, s[1].year)):
        (rest if item[1].room_id in seen else first).append(item)
        seen.add(item[1].room_id)
    return first + rest


@transaction.atomic
def create(*, title: str, created_via: str, **prefs) -> Visit:
    result = plan(**prefs)
    if not result["stops"]:
        raise ValueError("No achievement matches these preferences within the available time. "
                         "Widen the interests, domains or reality statuses, or allow more time.")
    visit = Visit.objects.create(
        title=title, audience=prefs["audience"], knowledge_level=prefs["knowledge_level"],
        available_minutes=prefs["available_minutes"], interests=prefs["interests"],
        preferred_domains=prefs["preferred_domains"], reality_statuses=prefs["reality_statuses"],
        created_via=created_via)
    VisitStop.objects.bulk_create(
        VisitStop(visit=visit, achievement=s["achievement"], position=i, duration_minutes=s["duration_minutes"],
                  reason=s["reason"])
        for i, s in enumerate(result["stops"], start=1))
    visit._unmatched_interests = result["unmatched_interests"]
    visit._skipped_achievements = result["skipped_achievements"]
    return visit


def renumber(visit: Visit) -> None:
    for i, stop in enumerate(visit.stops.order_by("position", "id"), start=1):
        if stop.position != i:
            stop.position = i
            stop.save(update_fields=["position"])


def total_minutes(stops: list[VisitStop]) -> int:
    total, rooms = 0, set()
    for i, s in enumerate(stops):
        total += s.duration_minutes + (ROOM_CHANGE_MINUTES if i and s.achievement.room_id not in rooms else 0)
        rooms.add(s.achievement.room_id)
    return total


def serialize(visit: Visit, include_edit_key: bool = False) -> dict:
    stops = list(visit.stops.select_related("achievement__domain", "achievement__room"))
    total = total_minutes(stops)
    statuses = {s.achievement.reality_status for s in stops}
    data = {
        "id": str(visit.id),
        "title": visit.title,
        "audience": visit.audience,
        "knowledge_level": visit.knowledge_level,
        "available_minutes": visit.available_minutes,
        "interests": visit.interests,
        "preferred_domains": visit.preferred_domains,
        "reality_statuses": visit.reality_statuses,
        "stops": [{
            "id": s.id, "position": s.position, "duration_minutes": s.duration_minutes,
            "reason": s.reason, "note": s.note, "achievement": card(s.achievement),
        } for s in stops],
        "stop_count": len(stops),
        "total_minutes": total,
        "room_change_minutes": ROOM_CHANGE_MINUTES,
        "remaining_minutes": visit.available_minutes - total,
        "includes_imagined_content": bool(statuses - {"existing"}),
        "share_url": frontend_url("visit", id=visit.id),
        "created_at": visit.created_at.isoformat(),
        "updated_at": visit.updated_at.isoformat(),
    }
    if hasattr(visit, "_unmatched_interests"):
        data["unmatched_interests"] = visit._unmatched_interests
        data["skipped_achievements"] = visit._skipped_achievements
    if include_edit_key:
        data["edit_key"] = visit.edit_key
        data["edit_url"] = frontend_url("visit_edit", id=visit.id, key=visit.edit_key)
    return data
