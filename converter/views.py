import json

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from .models import Conversion
from .quota import check, client_ip, usage_for

VALID_CATEGORIES = {c for c, _ in Conversion.CATEGORY_CHOICES}


def home(request):
    return render(request, "converter/home.html", {"usage": usage_for(request)})


def pricing(request):
    return render(request, "converter/pricing.html", {"limits": settings.PLAN_LIMITS})


@require_GET
def api_quota(request):
    return JsonResponse(usage_for(request))


@require_POST
def api_authorize(request):
    """Le navigateur demande l'autorisation AVANT de convertir ; si accordée, on compte la conversion."""
    try:
        data = json.loads(request.body or b"{}")
        category = str(data["category"])
        source = str(data.get("source", ""))[:16].lower()
        target = str(data.get("target", ""))[:16].lower()
        size_mb = float(data.get("size_mb", 0))
        files_count = int(data.get("files", 1))
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        return JsonResponse({"ok": False, "error": "Requête invalide."}, status=400)
    if category not in VALID_CATEGORIES or size_mb < 0 or files_count < 1:
        return JsonResponse({"ok": False, "error": "Requête invalide."}, status=400)

    allowed, message, usage = check(request, category, size_mb, files_count)
    if not allowed:
        return JsonResponse({"ok": False, "error": message, "usage": usage}, status=403)

    Conversion.objects.create(
        user=request.user if request.user.is_authenticated else None,
        session_key=request.session.session_key or "",
        ip=client_ip(request),
        category=category,
        source_format=source,
        target_format=target,
        size_mb=round(size_mb, 2),
    )
    return JsonResponse({"ok": True, "usage": usage_for(request)})
