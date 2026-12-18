from django.conf import settings
from django.db import models


class Conversion(models.Model):
    """Trace d'une conversion. Aucun contenu de fichier n'est stocké."""

    CATEGORY_CHOICES = [
        ("image", "Image"),
        ("pdf", "PDF"),
        ("office", "Bureautique"),
        ("media", "Audio / vidéo"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES)
    source_format = models.CharField(max_length=16)
    target_format = models.CharField(max_length=16)
    size_mb = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.source_format} → {self.target_format} ({self.created_at:%Y-%m-%d %H:%M})"
