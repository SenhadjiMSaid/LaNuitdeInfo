"""JSON storage for the museum data.

`data/museum_database.json` (the real dataset) is never modified. On first use it is
copied to `data/runtime_database.json`, which receives every write. Delete the runtime
file (or call `reset()`) to start again from the original data.

This module is the only place that knows the data lives in a JSON file: when the
Django models are ready, replace these functions and keep the views.
"""

import json
import os
import re
import shutil
import tempfile
import threading
import unicodedata
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
SEED_PATH = DATA_DIR / "museum_database.json"
RUNTIME_PATH = DATA_DIR / "runtime_database.json"

REALITY_STATUSES = ("existing", "in_development", "future_scenario")
# Fields shown when listing, to keep responses small (55 full records are ~78 KB).
SUMMARY_FIELDS = ("id", "title", "year", "domain", "room_id", "reality_status", "tags")
SEARCH_FIELDS = ("title", "description", "problem", "solution", "impact",
                 "real_world_inspiration", "historical_perspective")

_lock = threading.Lock()


def normalize(text: str) -> str:
    """Lowercase and strip accents so 'Énergie' matches 'energie'."""
    decomposed = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def _load() -> dict:
    if not RUNTIME_PATH.exists():
        shutil.copyfile(SEED_PATH, RUNTIME_PATH)
    with RUNTIME_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def _save(dataset: dict) -> None:
    # Write to a temporary file, then swap it in, so a crash never leaves half a file.
    fd, tmp = tempfile.mkstemp(dir=DATA_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(dataset, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, RUNTIME_PATH)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def reset() -> None:
    with _lock:
        shutil.copyfile(SEED_PATH, RUNTIME_PATH)


def get_overview() -> dict:
    """Museum description, rooms (in visit order) and domains."""
    with _lock:
        data = _load()
    return {
        "museum": data["museum"],
        "rooms": sorted(data["rooms"], key=lambda r: r["order"]),
        "domains": data["domains"],
    }


def room_ids() -> list[str]:
    with _lock:
        return [r["id"] for r in _load()["rooms"]]


def domain_ids() -> list[str]:
    with _lock:
        return [d["id"] for d in _load()["domains"]]


def _filter(items, room_id=None, domain=None, reality_status=None, year_from=None, year_to=None):
    return [
        a for a in items
        if (not room_id or a["room_id"] == room_id)
        and (not domain or a["domain"] == domain)
        and (not reality_status or a["reality_status"] == reality_status)
        and (year_from is None or a["year"] >= year_from)
        and (year_to is None or a["year"] <= year_to)
    ]


def list_achievements(**filters) -> list[dict]:
    """Summaries of the achievements matching the filters, sorted by year."""
    with _lock:
        items = _load()["achievements"]
    items = sorted(_filter(items, **filters), key=lambda a: (a["year"], a["id"]))
    return [{k: a[k] for k in SUMMARY_FIELDS} for a in items]


def get_achievement(achievement_id: str) -> dict | None:
    with _lock:
        return next((a for a in _load()["achievements"] if a["id"] == achievement_id), None)


def search_achievements(query: str, **filters) -> list[dict]:
    """Full records where every word of `query` appears (case and accent insensitive)."""
    with _lock:
        data = _load()
    room_names = {r["id"]: r["name"] for r in data["rooms"]}
    domain_names = {d["id"]: d["name"] for d in data["domains"]}
    words = normalize(query).split()
    results = []
    for a in _filter(data["achievements"], **filters):
        haystack = normalize(" ".join([
            *(a[f] for f in SEARCH_FIELDS), *a["tags"], str(a["year"]),
            room_names.get(a["room_id"], ""), domain_names.get(a["domain"], ""),
        ]))
        if all(w in haystack for w in words):
            results.append(a)
    return results


def title_exists(title: str) -> bool:
    key = normalize(title).strip()
    with _lock:
        return any(normalize(a["title"]).strip() == key for a in _load()["achievements"])


def _next_id(achievements: list[dict]) -> str:
    numbers = [int(m.group(1)) for a in achievements if (m := re.fullmatch(r"ach-(\d+)", a["id"]))]
    return f"ach-{max(numbers, default=0) + 1:03d}"


def preview_id() -> str:
    """The id the next added achievement will get."""
    with _lock:
        return _next_id(_load()["achievements"])


def add_achievement(fields: dict) -> dict:
    """Append an already validated achievement and give it the next ach-NNN id."""
    with _lock:
        data = _load()
        key = normalize(fields["title"]).strip()
        if any(normalize(a["title"]).strip() == key for a in data["achievements"]):
            raise ValueError(f"An achievement titled '{fields['title']}' already exists.")
        achievement = {"id": _next_id(data["achievements"]), **fields}
        data["achievements"].append(achievement)
        _save(data)
    return achievement
