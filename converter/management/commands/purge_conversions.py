"""Efface les traces de conversion (dont l'adresse IP) plus anciennes que la durée de conservation."""
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from converter.models import Conversion


class Command(BaseCommand):
    help = "Supprime les traces de conversion plus anciennes que CONVERSION_RETENTION_DAYS jours."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=None, help="Durée de conservation en jours.")

    def handle(self, *args, **options):
        days = options["days"] or settings.CONVERSION_RETENTION_DAYS
        cutoff = timezone.now() - timedelta(days=days)
        deleted, _ = Conversion.objects.filter(created_at__lt=cutoff).delete()
        self.stdout.write(f"{deleted} trace(s) de plus de {days} jours supprimée(s).")
