"""Django tests for the REST endpoints. They run on a throwaway copy of the dataset.

    python manage.py test MCP.MCP_test --settings=MCP.MCP_test.django_settings
"""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import TestCase

from MCP.MCP_test import store

BASE = "/api/mcp-test/"
SEED = json.loads(store.SEED_PATH.read_text(encoding="utf-8"))
TOTAL = len(SEED["achievements"])
VALID = {
    "title": "La forêt verticale de Lagos",
    "year": 2037,
    "domain": "cities",
    "room_id": "room-cities",
    "problem": "Les quartiers denses étouffent sous la chaleur l'été.",
    "description": "Des tours couvertes d'arbres rafraîchissent un quartier entier.",
    "solution": "Des façades végétalisées irriguées par l'eau de pluie recyclée.",
    "impact": "Moins de chaleur et plus de biodiversité en ville.",
    "tags": ["ville", "arbres", "chaleur"],
}


class ApiTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.runtime = Path(tmp.name) / "runtime.json"
        for name, value in {"RUNTIME_PATH": self.runtime, "DATA_DIR": Path(tmp.name)}.items():
            p = patch.object(store, name, value)
            p.start()
            self.addCleanup(p.stop)

    def get(self, path, params=None):
        return self.client.get(BASE + path, params or {})

    def post(self, data, query=""):
        return self.client.post(BASE + "achievements/" + query, json.dumps(data), content_type="application/json")

    def test_overview(self):
        data = self.get("overview/").json()
        self.assertEqual(data["museum"]["name"], SEED["museum"]["name"])
        self.assertEqual([r["order"] for r in data["rooms"]], sorted(r["order"] for r in SEED["rooms"]))
        self.assertEqual(len(data["domains"]), len(SEED["domains"]))

    def test_list_is_compact_and_complete(self):
        data = self.get("achievements/").json()
        self.assertEqual(data["count"], TOTAL)
        self.assertEqual(set(data["achievements"][0]), set(store.SUMMARY_FIELDS))
        years = [a["year"] for a in data["achievements"]]
        self.assertEqual(years, sorted(years))

    def test_list_filters(self):
        expected = [a["id"] for a in SEED["achievements"]
                    if a["room_id"] == "room-cosmos" and a["reality_status"] == "existing"]
        data = self.get("achievements/", {"room_id": "room-cosmos", "reality_status": "existing"}).json()
        self.assertEqual(sorted(a["id"] for a in data["achievements"]), sorted(expected))
        data = self.get("achievements/", {"year_from": 2040, "year_to": 2042}).json()
        self.assertTrue(data["count"] > 0 and all(2040 <= a["year"] <= 2042 for a in data["achievements"]))

    def test_list_rejects_bad_filters(self):
        self.assertEqual(self.get("achievements/", {"year_from": "abc"}).status_code, 400)
        self.assertEqual(self.get("achievements/", {"reality_status": "maybe"}).status_code, 400)

    def test_detail(self):
        self.assertEqual(self.get("achievements/ach-001/").json()["achievement"], SEED["achievements"][0])
        self.assertEqual(self.get("achievements/ach-999/").status_code, 404)

    def test_search_ignores_case_and_accents(self):
        ids = [a["id"] for a in self.get("achievements/search/", {"q": "LUNE"}).json()["achievements"]]
        self.assertIn("ach-001", ids)
        self.assertGreater(self.get("achievements/search/", {"q": "energie"}).json()["count"], 0)

    def test_search_does_not_match_field_names(self):
        self.assertEqual(self.get("achievements/search/", {"q": "reality_status"}).json()["count"], 0)

    def test_search_requires_query(self):
        self.assertEqual(self.get("achievements/search/").status_code, 400)

    def test_add_then_retrieve(self):
        r = self.post(VALID)
        self.assertEqual(r.status_code, 201, r.content)
        created = r.json()["achievement"]
        self.assertEqual(created["id"], f"ach-{TOTAL + 1:03d}")
        self.assertEqual(created["reality_status"], "future_scenario")
        self.assertEqual(list(created), list(SEED["achievements"][0]))  # same fields, same order
        self.assertEqual(self.get(f"achievements/{created['id']}/").json()["achievement"], created)
        self.assertEqual(self.get("achievements/search/", {"q": "lagos"}).json()["count"], 1)
        # Saved in the runtime copy; the original dataset is untouched.
        self.assertEqual(len(json.loads(self.runtime.read_text(encoding="utf-8"))["achievements"]), TOTAL + 1)
        self.assertEqual(len(json.loads(store.SEED_PATH.read_text(encoding="utf-8"))["achievements"]), TOTAL)

    def test_dry_run_does_not_save(self):
        r = self.post(VALID, "?dry_run=1")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["achievement"]["id"], f"ach-{TOTAL + 1:03d}")
        self.assertEqual(self.get("achievements/").json()["count"], TOTAL)

    def test_duplicate_title_rejected(self):
        self.assertEqual(self.post({**VALID, "title": SEED["achievements"][0]["title"].upper()}).status_code, 400)

    def test_existing_needs_sources(self):
        r = self.post({**VALID, "reality_status": "existing"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("sources", r.json()["fields"])
        r = self.post({**VALID, "reality_status": "existing", "sources": ["https://example.org/article"]})
        self.assertEqual(r.status_code, 201)

    def test_invalid_values_rejected(self):
        for field, value in [("room_id", "room-kitchen"), ("domain", "magic"), ("year", 1999),
                             ("reality_status", "maybe"), ("tags", []), ("problem", "court"),
                             ("title", ""), ("sources", ["not-a-url"])]:
            with self.subTest(field=field):
                r = self.post({**VALID, field: value})
                self.assertEqual(r.status_code, 400)
                self.assertIn(field, r.json()["fields"])

    def test_write_token_enforced_when_configured(self):
        with patch.dict(os.environ, {"MCP_TEST_WRITE_TOKEN": "s3cret"}):
            self.assertEqual(self.post(VALID).status_code, 403)
            r = self.client.post(BASE + "achievements/", json.dumps(VALID), content_type="application/json",
                                 headers={"X-MCP-Token": "s3cret"})
            self.assertEqual(r.status_code, 201)
