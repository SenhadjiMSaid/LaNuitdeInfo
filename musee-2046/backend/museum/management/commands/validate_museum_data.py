"""Commande de validation du catalogue JSON."""

from django.core.management.base import BaseCommand, CommandError

from museum.services.data_service import DataUnavailable, get_data


class Command(BaseCommand):
    help = 'Valide la structure et les références du catalogue du musée.'

    def handle(self, *args, **options):
        try:
            data = get_data()
        except DataUnavailable as exc:
            raise CommandError('Catalogue indisponible ou invalide.') from exc
        self.stdout.write(self.style.SUCCESS(
            f"Catalogue valide : {len(data['domains'])} domaines, "
            f"{len(data['rooms'])} salles, "
            f"{len(data['achievements'])} réalisations."
        ))
