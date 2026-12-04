"""Published achievements: their API shapes, advanced search and comparison.

Search runs in Python over the published achievements: the museum holds dozens of
records, so this is simple and fast. Swap for database full-text search if it grows
to thousands.
"""

from collections import Counter
from math import ceil
from urllib.parse import urlparse

from django.conf import settings

from ..models import Achievement, Domain, MuseumInfo, RealityStatus, Room
from ..text import normalize, tokens

REALITY_LABELS = dict(RealityStatus.choices)
DISCLAIMER = ("Les fiches « in_development » et « future_scenario » sont des récits imaginés, "
              "pas des faits ni des prédictions certaines. Seules les fiches « existing » décrivent des faits.")

# Where a search term counts, and how much.
FIELD_WEIGHTS = {
    "title": 5.0, "tags": 4.0, "problem": 2.0, "description": 2.0, "solution": 2.0, "impact": 2.0,
    "real_world_inspiration": 1.0, "historical_perspective": 0.5,
}
TEXT_FIELDS = ("problem", "description", "solution", "impact", "real_world_inspiration", "historical_perspective")


def published():
    return Achievement.objects.select_related("domain", "room")


def frontend_url(page: str, **values) -> str:
    """Link to a website page; the paths come from settings.MUSEUM_FRONTEND_ROUTES."""
    path = settings.MUSEUM_FRONTEND_ROUTES[page].format(**values)
    return f"{settings.MUSEUM_FRONTEND_URL.rstrip('/')}/{path.lstrip('/')}"


def card(a: Achievement) -> dict:
    """Compact shape for exhibition cards and result lists."""
    return {
        "id": a.id,
        "title": a.title,
        "year": a.year,
        "domain": {"id": a.domain_id, "name": a.domain.name},
        "room": {"id": a.room_id, "name": a.room.name, "order": a.room.order},
        "reality_status": a.reality_status,
        "reality_label": REALITY_LABELS[a.reality_status],
        "is_imagined": a.reality_status != RealityStatus.EXISTING,
        "tags": list(a.tags),
        "summary": a.description,
        "source_count": len(a.sources),
        "image_url": image_url(a.image),
        "image_alt": a.image_alt,
        "url": frontend_url("achievement", id=a.id),
    }


def image_url(path: str) -> str | None:
    """Absolute link to an illustration served by the website, or None (the site shows a placeholder)."""
    if not path:
        return None
    if path.startswith(("http://", "https://")):
        return path
    return f"{settings.MUSEUM_FRONTEND_URL.rstrip('/')}/{path.lstrip('/')}"


def detail(a: Achievement) -> dict:
    """Every field of the museum schema, plus the card fields."""
    return {
        **card(a),
        "problem": a.problem,
        "description": a.description,
        "solution": a.solution,
        "impact": a.impact,
        "real_world_inspiration": a.real_world_inspiration,
        "historical_perspective": a.historical_perspective,
        "image_prompt": a.image_prompt,
        "sources": [{"url": url, "host": source_host(url)} for url in a.sources],
    }


def source_host(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def overview() -> dict:
    counts_by_room = Counter(published().values_list("room_id", flat=True))
    counts_by_domain = Counter(published().values_list("domain_id", flat=True))
    counts_by_status = Counter(published().values_list("reality_status", flat=True))
    museum = MuseumInfo.current()
    return {
        "museum": {k: museum[k] for k in ("name", "description", "perspective_year", "start_year", "end_year")
                   if k in museum},
        "disclaimer": DISCLAIMER,
        "rooms": [{"id": r.id, "name": r.name, "description": r.description, "order": r.order,
                   "achievement_count": counts_by_room[r.id]} for r in Room.objects.all()],
        "domains": [{"id": d.id, "name": d.name, "achievement_count": counts_by_domain[d.id]}
                    for d in Domain.objects.all()],
        "reality_statuses": [{"id": value, "label": label, "achievement_count": counts_by_status[value]}
                             for value, label in RealityStatus.choices],
        "achievement_count": sum(counts_by_status.values()),
    }


def exhibition() -> dict:
    """Everything the website shows, in the exact shape of its data file (frontend/public/data/
    expositions.json), so the site can read the live museum instead of the static file. Only
    published content: approved proposals and corrections appear, pending ones never do."""
    museum = MuseumInfo.current()
    return {
        "museum": museum or {"name": "Musée 2046", "disclaimer": DISCLAIMER},
        "domains": [{"id": d.id, "name": d.name} for d in Domain.objects.all()],
        "rooms": [{"id": r.id, "name": r.name, "description": r.description, "order": r.order}
                  for r in Room.objects.all()],
        "achievements": [{
            "id": a.id, "title": a.title, "year": a.year, "domain": a.domain_id, "room_id": a.room_id,
            "problem": a.problem, "description": a.description, "solution": a.solution, "impact": a.impact,
            "real_world_inspiration": a.real_world_inspiration, "reality_status": a.reality_status,
            "historical_perspective": a.historical_perspective, "tags": list(a.tags),
            "image_prompt": a.image_prompt, "sources": list(a.sources),
            "image": a.image, "image_alt": a.image_alt,
        } for a in published().order_by("room__order", "year", "id")],
    }


# --- Search ------------------------------------------------------------------------------

def _field_tokens(a: Achievement) -> dict[str, set[str]]:
    index = {field: set(tokens(getattr(a, field))) for field in FIELD_WEIGHTS if field != "tags"}
    index["tags"] = {t for tag in a.tags for t in tokens(tag)}
    return index


def _term_matches(term: str, words: set[str]) -> bool:
    return term in words or (len(term) >= 3 and any(w.startswith(term) for w in words))


def _score(index: dict[str, set[str]], terms: list[str]) -> tuple[float, set[str], int]:
    """(score, matched fields, number of query terms matched)."""
    score, fields, matched_terms = 0.0, set(), 0
    for term in terms:
        hit = [f for f, words in index.items() if _term_matches(term, words)]
        if hit:
            matched_terms += 1
            fields.update(hit)
            score += sum(FIELD_WEIGHTS[f] for f in hit)
    return score, fields, matched_terms


def _snippet(a: Achievement, fields: set[str], length: int = 180) -> str:
    for field in ("description", "problem", "solution", "impact", "real_world_inspiration", "historical_perspective"):
        if field in fields:
            text = getattr(a, field)
            return text if len(text) <= length else text[: length - 1].rsplit(" ", 1)[0] + "…"
    return a.description[:length]


def search(q: str = "", tags=(), domains=(), rooms=(), statuses=(), year_from=None, year_to=None,
           sort: str = "relevance", page: int = 1, page_size: int = 10) -> dict:
    """Combined filters + relevance-ranked keyword search. Every argument is already validated."""
    items = list(published())
    wanted_tags = {normalize(t).strip() for t in tags}
    items = [
        a for a in items
        if (not domains or a.domain_id in domains)
        and (not rooms or a.room_id in rooms)
        and (not statuses or a.reality_status in statuses)
        and (year_from is None or a.year >= year_from)
        and (year_to is None or a.year <= year_to)
        and wanted_tags <= {normalize(t).strip() for t in a.tags}
    ]

    terms = list(dict.fromkeys(tokens(q))) if q else []
    match_mode = None
    scored = [(a, 0.0, set()) for a in items]
    if q.strip() and not terms:  # only common words ("de la"): nothing to search for
        match_mode, scored = "no_terms", []
    if terms:
        results = [(a, *_score(_field_tokens(a), terms)) for a in items]
        match_mode = "all_terms"
        scored = [(a, s, f) for a, s, f, n in results if n == len(terms)]
        if not scored and len(terms) > 1:  # fall back to partial matches, best first
            match_mode = "any_term"
            scored = [(a, s * n / len(terms), f) for a, s, f, n in results if n > 0]

    if sort == "year":
        scored.sort(key=lambda r: (r[0].year, r[0].id))
    elif sort == "-year":
        scored.sort(key=lambda r: (-r[0].year, r[0].id))
    else:
        scored.sort(key=lambda r: (-r[1], r[0].year, r[0].id))

    total = len(scored)
    pages = max(1, ceil(total / page_size))
    window = scored[(page - 1) * page_size: page * page_size]
    return {
        "query": q,
        "terms": terms,
        "match_mode": match_mode,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
        "has_next": page < pages,
        "results": [
            {**card(a), "score": round(s, 2), "matched_fields": sorted(f),
             "snippet": _snippet(a, f) if f else a.description}
            for a, s, f in window
        ],
        "facets": {
            "domains": _facet(a.domain_id for a, _, _ in scored),
            "rooms": _facet(a.room_id for a, _, _ in scored),
            "reality_statuses": _facet(a.reality_status for a, _, _ in scored),
            "years": _facet(a.year for a, _, _ in scored),
        },
        "available_filters": available_filters(),
        "disclaimer": DISCLAIMER,
    }


def available_filters() -> dict:
    """Every valid filter value, whatever the current filters: lets clients discover the ids."""
    return {
        "domains": [{"id": d.id, "name": d.name} for d in Domain.objects.all()],
        "rooms": [{"id": r.id, "name": r.name} for r in Room.objects.all()],
        "reality_statuses": [{"id": value, "label": label} for value, label in RealityStatus.choices],
    }


def _facet(values) -> list[dict]:
    return [{"value": v, "count": n} for v, n in sorted(Counter(values).items())]


# --- Comparison ------------------------------------------------------------------------

COMPARE_ROWS = [
    # key, label, kind
    ("year", "Année", "number"),
    ("domain", "Domaine", "ref"),
    ("room", "Salle", "ref"),
    ("reality_status", "Statut de réalité", "status"),
    ("technologies", "Technologies et thèmes (tags)", "list"),
    ("problem", "Problème", "text"),
    ("solution", "Solution", "text"),
    ("impact", "Impact", "text"),
    ("real_world_inspiration", "Inspiration scientifique réelle", "text"),
    ("sources", "Sources", "list"),
]


def compare(ids: list[str]) -> dict:
    """Side-by-side data from the dataset only. Missing values stay null; nothing is estimated."""
    from .graph import edges_between  # local import: graph depends on catalog

    found = {a.id: a for a in published().filter(id__in=ids)}
    missing = [i for i in ids if i not in found]
    if missing:
        raise LookupError(f"Unknown achievement id(s): {', '.join(missing)}.")
    items = [found[i] for i in ids]

    def value(a: Achievement, key: str):
        if key == "domain":
            return {"id": a.domain_id, "name": a.domain.name}
        if key == "room":
            return {"id": a.room_id, "name": a.room.name}
        if key == "reality_status":
            return {"id": a.reality_status, "label": REALITY_LABELS[a.reality_status]}
        if key == "technologies":
            return list(a.tags)
        if key == "sources":
            return list(a.sources)
        text = getattr(a, key)
        return text if text not in ("", None) else None

    rows = []
    for key, label, kind in COMPARE_ROWS:
        values = {a.id: value(a, key) for a in items}
        distinct = {repr(v) for v in values.values()}
        rows.append({"key": key, "label": label, "kind": kind, "values": values,
                     "identical": len(distinct) == 1,
                     "missing": [i for i, v in values.items() if v in (None, [])]})

    tag_sets = [{normalize(t) for t in a.tags} for a in items]
    years = [a.year for a in items]
    statuses = Counter(a.reality_status for a in items)
    notes = []
    imagined = [a.id for a in items if a.reality_status != RealityStatus.EXISTING]
    if imagined and len(imagined) < len(items):
        notes.append("Cette comparaison mêle des faits réels et des récits imaginés : "
                     + ", ".join(imagined) + " sont imaginés (in_development ou future_scenario).")
    elif imagined:
        notes.append("Toutes ces fiches sont des récits imaginés (in_development ou future_scenario), pas des faits.")
    for a in items:
        if not a.sources:
            notes.append(f"{a.id} n'a aucune source dans le jeu de données.")

    return {
        "ids": ids,
        "achievements": [detail(a) for a in items],
        "rows": rows,
        "common": {
            "same_domain": len({a.domain_id for a in items}) == 1,
            "same_room": len({a.room_id for a in items}) == 1,
            "shared_tags": sorted(t for t in set.intersection(*tag_sets)) if tag_sets else [],
            "reality_statuses": dict(statuses),
            "year_min": min(years),
            "year_max": max(years),
            "year_span": max(years) - min(years),
            "chronological_order": [a.id for a in sorted(items, key=lambda x: (x.year, x.id))],
        },
        "relations": edges_between(ids),
        "notes": notes,
        "disclaimer": DISCLAIMER,
    }
