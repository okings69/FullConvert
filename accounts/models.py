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


class UsdtPayment(models.Model):
    """Paiement Pro déclaré par le client, à vérifier sur la blockchain puis valider dans /admin/."""

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, "En attente"),
        (STATUS_APPROVED, "Validé"),
        (STATUS_REJECTED, "Refusé"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="usdt_payments")
    tx_hash = models.CharField("hash de transaction", max_length=80, unique=True)
    network = models.CharField("réseau", max_length=20)
    amount = models.DecimalField("montant attendu (USDT)", max_digits=10, decimal_places=2)
    days = models.PositiveIntegerField("durée Pro (jours)")
    status = models.CharField("statut", max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField("déclaré le", auto_now_add=True)
    reviewed_at = models.DateTimeField("traité le", null=True, blank=True)
    note = models.CharField("note", max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "paiement USDT"
        verbose_name_plural = "paiements USDT"

    def __str__(self):
        return f"{self.user} · {self.amount} USDT · {self.get_status_display()}"

    @property
    def explorer_url(self):
        tx = self.tx_hash
        if self.network == "TRC20":
            return f"https://tronscan.org/#/transaction/{tx}"
        if self.network == "BEP20":
            return f"https://bscscan.com/tx/{tx}"
        if self.network == "ERC20":
            return f"https://etherscan.io/tx/{tx}"
        if self.network == "POLYGON":
            return f"https://polygonscan.com/tx/{tx}"
        return ""

    def approve(self):
        """Valide le paiement et prolonge l'abonnement Pro à partir de sa fin actuelle."""
        if self.status == self.STATUS_APPROVED:
            return
        profile = self.user.profile
        now = timezone.now()
        start = profile.pro_until if (profile.plan == Profile.PLAN_PRO and profile.pro_until and profile.pro_until > now) else now
        profile.plan = Profile.PLAN_PRO
        profile.pro_until = start + timezone.timedelta(days=self.days)
        profile.save(update_fields=["plan", "pro_until"])
        self.status = self.STATUS_APPROVED
        self.reviewed_at = now
        self.save(update_fields=["status", "reviewed_at"])

    def reject(self):
        if self.status != self.STATUS_PENDING:
            return
        self.status = self.STATUS_REJECTED
        self.reviewed_at = timezone.now()
        self.save(update_fields=["status", "reviewed_at"])
