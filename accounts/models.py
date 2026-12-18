from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class Profile(models.Model):
    PLAN_FREE = "free"
    PLAN_PRO = "pro"
    PLAN_CHOICES = [(PLAN_FREE, "Gratuit"), (PLAN_PRO, "Pro")]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    plan = models.CharField(max_length=10, choices=PLAN_CHOICES, default=PLAN_FREE)
    pro_until = models.DateTimeField(null=True, blank=True, help_text="Fin de l'abonnement Pro")

    def __str__(self):
        return f"{self.user} ({self.effective_plan})"

    @property
    def effective_plan(self):
        if self.plan == self.PLAN_PRO and (self.pro_until is None or self.pro_until > timezone.now()):
            return self.PLAN_PRO
        return self.PLAN_FREE


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
