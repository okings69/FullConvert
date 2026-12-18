"""Calcul des droits et du quota journalier selon la formule de l'utilisateur."""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import Conversion


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")


def plan_for(request):
    user = request.user
    if not user.is_authenticated:
        return "anon"
    profile = getattr(user, "profile", None)
    return profile.effective_plan if profile else "free"


def _todays_conversions(request):
    since = timezone.now() - timedelta(hours=24)
    qs = Conversion.objects.filter(created_at__gte=since)
    if request.user.is_authenticated:
        return qs.filter(user=request.user)
    if not request.session.session_key:
        request.session.save()
    # Un visiteur anonyme est compté par session ET par IP, pour limiter le contournement
    # par simple suppression des cookies.
    from django.db.models import Q

    return qs.filter(user__isnull=True).filter(
        Q(session_key=request.session.session_key) | Q(ip=client_ip(request))
    )


def usage_for(request):
    plan = plan_for(request)
    limits = settings.PLAN_LIMITS[plan]
    used = _todays_conversions(request).count()
    daily = limits["daily"]
    return {
        "plan": plan,
        "used": used,
        "daily": daily,
        "remaining": None if daily is None else max(daily - used, 0),
        "max_mb": limits["max_mb"],
        "batch": limits["batch"],
        "media": limits["media"],
    }


def check(request, category, size_mb, files_count=1):
    """Retourne (autorisé, message, usage)."""
    usage = usage_for(request)
    if category == "media" and not usage["media"]:
        return False, "L'audio et la vidéo nécessitent un compte (gratuit).", usage
    if files_count > 1 and not usage["batch"]:
        return False, "La conversion de plusieurs fichiers à la fois est réservée à la formule Pro.", usage
    if size_mb > usage["max_mb"]:
        return False, f"Fichier trop lourd : {usage['max_mb']} Mo maximum avec votre formule.", usage
    if usage["remaining"] is not None and usage["remaining"] < 1:
        return False, "Quota du jour atteint. Revenez dans 24 h ou passez à la formule Pro.", usage
    return True, "", usage
