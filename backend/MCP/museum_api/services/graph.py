"""Knowledge graph of the published achievements, computed from the dataset.

Nodes are achievements. Edges are typed relationships, each with its basis:
  - explicit: read directly from structured fields (same tag, same source organization,
    same domain or room, chronological order within a domain);
  - inferred: derived from the text, deterministically (a tag of one achievement appears
    as a phrase in the text of another).
No edge claims a scientific dependency: the explanations say exactly what the dataset shows.

The graph is small (dozens of nodes) and rebuilt in memory when the data changes,
so no graph database is needed.
"""

from collections import defaultdict, deque
from itertools import combinations

from ..models import Achievement
from ..text import normalize, tokens
from .catalog import published, source_host

RELATION_TYPES = {
    "shared_tag": {
        "label": "Thème commun", "basis": "explicit", "directed": False, "default": True,
        "description": "Les deux fiches portent le même tag.",
    },
    "shared_theme": {
        "label": "Thème mentionné", "basis": "inferred", "directed": False, "default": True,
        "description": "Un tag de l'une apparaît comme expression dans le texte de l'autre.",
    },
    "shared_source": {
        "label": "Même organisation source", "basis": "explicit", "directed": False, "default": True,
        "description": "Les deux fiches citent des sources du même site (même organisation ou média).",
    },
    "timeline": {
        "label": "Suite chronologique", "basis": "explicit", "directed": True, "default": True,
        "description": "Fiche suivante dans le temps au sein du même domaine. Ordre chronologique, "
                       "pas une dépendance démontrée.",
    },
    "same_domain": {
        "label": "Même domaine", "basis": "explicit", "directed": False, "default": False,
        "description": "Les deux fiches appartiennent au même domaine scientifique.",
    },
    "same_room": {
        "label": "Même salle", "basis": "explicit", "directed": False, "default": False,
        "description": "Les deux fiches sont exposées dans la même salle.",
    },
}
DEFAULT_TYPES = [t for t, spec in RELATION_TYPES.items() if spec["default"]]
WEIGHTS = {"shared_tag": 3.0, "shared_theme": 1.5, "shared_source": 1.0, "timeline": 1.0,
           "same_domain": 0.5, "same_room": 0.5}
THEME_FIELDS = ("title", "problem", "description", "solution", "impact", "real_world_inspiration")

_cache: dict = {"key": None, "graph": None}


def _contains(phrase: list[str], words: list[str]) -> bool:
    n = len(phrase)
    return any(words[i:i + n] == phrase for i in range(len(words) - n + 1))


def node(a: Achievement) -> dict:
    return {
        "id": a.id, "title": a.title, "year": a.year,
        "domain": a.domain_id, "domain_name": a.domain.name,
        "room": a.room_id, "room_name": a.room.name,
        "reality_status": a.reality_status, "tags": list(a.tags),
    }


def _edge(kind: str, a: Achievement, b: Achievement, explanation: str, evidence: list[dict]) -> dict:
    spec = RELATION_TYPES[kind]
    return {
        "id": f"{a.id}--{b.id}--{kind}",
        "source": a.id, "target": b.id, "type": kind, "label": spec["label"],
        "basis": spec["basis"], "directed": spec["directed"],
        "cross_domain": a.domain_id != b.domain_id,
        "weight": WEIGHTS[kind] * max(1, len(evidence)) if kind in ("shared_tag", "shared_theme") else WEIGHTS[kind],
        "explanation": explanation,
        "evidence": evidence,
    }


def _build(items: list[Achievement]) -> dict:
    by_id = {a.id: a for a in items}
    edges = []
    tag_names = {a.id: {normalize(t).strip(): t for t in a.tags} for a in items}
    text_tokens = {a.id: {f: tokens(getattr(a, f)) for f in THEME_FIELDS} for a in items}
    hosts = {a.id: {source_host(u) for u in a.sources} for a in items}

    for a, b in combinations(items, 2):
        shared = sorted(set(tag_names[a.id]) & set(tag_names[b.id]))
        if shared:
            names = [tag_names[a.id][t] for t in shared]
            edges.append(_edge(
                "shared_tag", a, b,
                f"{a.id} et {b.id} partagent le(s) tag(s) : {', '.join(names)}.",
                [{"field": "tags", "value": n, "in": [a.id, b.id]} for n in names]))

        # A tag of one, written as a phrase in the other's text (tags already shared are skipped).
        evidence = []
        for src, dst in ((a, b), (b, a)):
            for key, tag in tag_names[src.id].items():
                if key in shared:
                    continue
                phrase = tokens(tag)
                fields = [f for f in THEME_FIELDS if phrase and _contains(phrase, text_tokens[dst.id][f])]
                if fields:
                    evidence.append({"tag": tag, "tag_of": src.id, "found_in": dst.id, "fields": fields})
        if evidence:
            parts = [f"« {e['tag']} » (tag de {e['tag_of']}) apparaît dans {e['found_in']} ({', '.join(e['fields'])})"
                     for e in evidence]
            edges.append(_edge("shared_theme", a, b, "; ".join(parts) + ".", evidence))

        common_hosts = sorted(hosts[a.id] & hosts[b.id])
        if common_hosts:
            edges.append(_edge(
                "shared_source", a, b,
                f"{a.id} et {b.id} citent des sources de {', '.join(common_hosts)}.",
                [{"field": "sources", "value": h, "in": [a.id, b.id]} for h in common_hosts]))

        if a.domain_id == b.domain_id:
            edges.append(_edge("same_domain", a, b, f"Même domaine : {a.domain.name}.",
                               [{"field": "domain", "value": a.domain_id}]))
        if a.room_id == b.room_id:
            edges.append(_edge("same_room", a, b, f"Même salle : {a.room.name}.",
                               [{"field": "room_id", "value": a.room_id}]))

    by_domain = defaultdict(list)
    for a in items:
        by_domain[a.domain_id].append(a)
    for group in by_domain.values():
        group.sort(key=lambda x: (x.year, x.id))
        for earlier, later in zip(group, group[1:]):
            edges.append(_edge(
                "timeline", earlier, later,
                f"Dans le domaine « {earlier.domain.name} », {later.id} ({later.year}) vient après "
                f"{earlier.id} ({earlier.year}). Ordre chronologique seulement.",
                [{"field": "year", "value": [earlier.year, later.year]}, {"field": "domain", "value": earlier.domain_id}]))

    adjacency = defaultdict(list)
    for e in edges:
        adjacency[e["source"]].append(e)
        adjacency[e["target"]].append(e)
    return {"by_id": by_id, "edges": edges, "adjacency": adjacency}


def graph() -> dict:
    items = list(published())
    key = (len(items), max((a.updated_at for a in items), default=None))
    if _cache["key"] != key:
        _cache.update(key=key, graph=_build(items))
    return _cache["graph"]


def _other(edge: dict, node_id: str) -> str:
    return edge["target"] if edge["source"] == node_id else edge["source"]


def explore(center: str | None = None, depth: int = 1, types=None, basis: str = "all",
            domains=(), rooms=(), max_nodes: int = 60) -> dict:
    """A subgraph: around `center` (breadth-first, strongest links first) or the whole filtered graph."""
    g = graph()
    types = list(types or DEFAULT_TYPES)
    if center is not None and center not in g["by_id"]:
        raise LookupError(f"Unknown achievement id: {center}.")

    def node_ok(node_id: str) -> bool:
        a = g["by_id"][node_id]
        return node_id == center or ((not domains or a.domain_id in domains) and (not rooms or a.room_id in rooms))

    def edge_ok(e: dict) -> bool:
        return e["type"] in types and (basis == "all" or e["basis"] == basis)

    if center is None:
        selected = [i for i in g["by_id"] if node_ok(i)]
        truncated = len(selected) > max_nodes
        if truncated:  # keep the most connected achievements
            links = defaultdict(int)
            for e in g["edges"]:
                if edge_ok(e):
                    links[e["source"]] += 1
                    links[e["target"]] += 1
            selected.sort(key=lambda i: -links[i])
        selected = set(selected[:max_nodes])
        hops = {}
    else:
        hops = {center: 0}
        queue = deque([center])
        truncated = False
        while queue:
            current = queue.popleft()
            if hops[current] >= depth:
                continue
            neighbours = sorted((e for e in g["adjacency"][current] if edge_ok(e) and node_ok(_other(e, current))),
                                key=lambda e: -e["weight"])
            for e in neighbours:
                other = _other(e, current)
                if other in hops:
                    continue
                if len(hops) >= max_nodes:
                    truncated = True
                    break
                hops[other] = hops[current] + 1
                queue.append(other)
        selected = set(hops)

    edges = [e for e in g["edges"] if edge_ok(e) and e["source"] in selected and e["target"] in selected]
    degree = defaultdict(int)
    for e in edges:
        degree[e["source"]] += 1
        degree[e["target"]] += 1
    nodes = [{**node(g["by_id"][i]), "degree": degree[i], **({"hops": hops[i]} if i in hops else {})}
             for i in sorted(selected, key=lambda x: (g["by_id"][x].year, x))]
    return {
        "center": center,
        "depth": depth if center else None,
        "filters": {"relation_types": types, "basis": basis, "domains": list(domains), "rooms": list(rooms)},
        "nodes": nodes,
        "edges": edges,
        "truncated": truncated,
        "stats": {
            "node_count": len(nodes), "edge_count": len(edges),
            "cross_domain_edges": sum(e["cross_domain"] for e in edges),
            "explicit_edges": sum(e["basis"] == "explicit" for e in edges),
            "inferred_edges": sum(e["basis"] == "inferred" for e in edges),
        },
        "relation_types": [{"type": t, **spec} for t, spec in RELATION_TYPES.items()],
    }


def related(achievement_id: str, limit: int = 6) -> list[dict]:
    """Strongest neighbours of one achievement over the default relation types, merged per neighbour."""
    g = graph()
    merged: dict[str, dict] = {}
    for e in g["adjacency"].get(achievement_id, []):
        if e["type"] not in DEFAULT_TYPES:
            continue
        other = _other(e, achievement_id)
        entry = merged.setdefault(other, {**node(g["by_id"][other]), "score": 0.0, "relations": []})
        entry["score"] += e["weight"]
        entry["relations"].append({"type": e["type"], "label": e["label"], "basis": e["basis"],
                                   "explanation": e["explanation"]})
    ranked = sorted(merged.values(), key=lambda r: (-r["score"], r["year"], r["id"]))
    return ranked[:limit]


def edges_between(ids: list[str]) -> list[dict]:
    """Default-type edges among these achievements (same domain/room are reported apart by compare)."""
    wanted = set(ids)
    return [e for e in graph()["edges"]
            if e["type"] in DEFAULT_TYPES and e["source"] in wanted and e["target"] in wanted]
