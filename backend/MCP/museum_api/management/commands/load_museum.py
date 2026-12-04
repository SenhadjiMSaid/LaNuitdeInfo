"""Load (or refresh) rooms, domains and achievements from the original dataset.

    python manage.py load_museum --settings=MCP.django_settings
    python manage.py load_museum --settings=MCP.django_settings --refresh

The JSON file is only read. By default only missing records are created, so approved
corrections are kept. --refresh overwrites existing achievements with the file's version.
Achievements added since (approved proposals), contributions, visits and activities are never touched.
"""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from MCP.museum_api.models import Achievement, Domain, RealityStatus, Room

FIELDS = ("title", "year", "problem", "description", "solution", "impact", "real_world_inspiration",
          "reality_status", "historical_perspective", "tags", "image_prompt", "sources")


class Command(BaseCommand):
    help = "Load the museum dataset (rooms, domains, achievements) into the database."

    def add_arguments(self, parser):
        parser.add_argument("--path", default=str(settings.MUSEUM_SEED_PATH))
        parser.add_argument("--refresh", action="store_true", help="Overwrite existing achievements from the file.")

    @transaction.atomic
    def handle(self, *args, path, refresh, **options):
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"Cannot read {path}: {exc}") from exc

        for r in data["rooms"]:
            Room.objects.update_or_create(id=r["id"], defaults={"name": r["name"], "description": r.get("description", ""),
                                                                 "order": r.get("order", 0)})
        for d in data["domains"]:
            Domain.objects.update_or_create(id=d["id"], defaults={"name": d["name"]})

        statuses = set(RealityStatus.values)
        created = updated = 0
        existing = set(Achievement.objects.values_list("id", flat=True))
        for a in data["achievements"]:
            if a["reality_status"] not in statuses:
                raise CommandError(f"{a['id']}: unknown reality_status {a['reality_status']!r}.")
            if a["id"] in existing and not refresh:
                continue
            defaults = {k: a.get(k, [] if k in ("tags", "sources") else "") for k in FIELDS}
            _, was_created = Achievement.objects.update_or_create(
                id=a["id"], defaults={**defaults, "domain_id": a["domain"], "room_id": a["room_id"]})
            created += was_created
            updated += not was_created
        self.stdout.write(self.style.SUCCESS(
            f"{len(data['rooms'])} rooms, {len(data['domains'])} domains, "
            f"{created} achievements created, {updated} updated, "
            f"{len(data['achievements']) - created - updated} already present (kept)."))
