from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Profile, UsdtPayment


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "pro_until")
    list_filter = ("plan",)
    search_fields = ("user__username", "user__email")


@admin.register(UsdtPayment)
class UsdtPaymentAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "amount", "network", "transaction", "status")
    list_filter = ("status", "network")
    search_fields = ("user__username", "user__email", "tx_hash")
    readonly_fields = ("user", "tx_hash", "network", "amount", "days", "created_at", "reviewed_at", "transaction")
    fields = ("user", "transaction", "tx_hash", "network", "amount", "days", "status", "created_at", "reviewed_at", "note")
    actions = ["approve_payments", "reject_payments"]

    @admin.display(description="Vérifier")
    def transaction(self, obj):
        if not obj.explorer_url:
            return "—"
        return format_html('<a href="{}" target="_blank" rel="noopener">Voir sur l\'explorateur</a>', obj.explorer_url)

    def save_model(self, request, obj, form, change):
        # Changer le statut à la main dans la fiche passe aussi par approve()/reject().
        if change and "status" in form.changed_data:
            new_status = obj.status
            obj.status = form.initial["status"]
            super().save_model(request, obj, form, change)
            if new_status == UsdtPayment.STATUS_APPROVED:
                obj.approve()
            elif new_status == UsdtPayment.STATUS_REJECTED:
                obj.reject()
            return
        super().save_model(request, obj, form, change)

    @admin.action(description="Valider et activer Pro")
    def approve_payments(self, request, queryset):
        done = 0
        for payment in queryset.filter(status=UsdtPayment.STATUS_PENDING).select_related("user__profile"):
            payment.approve()
            done += 1
        self.message_user(request, f"{done} paiement(s) validé(s), Pro activé.", messages.SUCCESS)

    @admin.action(description="Refuser")
    def reject_payments(self, request, queryset):
        done = 0
        for payment in queryset.filter(status=UsdtPayment.STATUS_PENDING):
            payment.reject()
            done += 1
        self.message_user(request, f"{done} paiement(s) refusé(s).", messages.WARNING)
