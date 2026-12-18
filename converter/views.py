import json

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from .models import Conversion
from .quota import check, client_ip, usage_for
from .ratelimit import ratelimit
from .tools import FAMILIES, TOOLS

VALID_CATEGORIES = {c for c, _ in Conversion.CATEGORY_CHOICES}


def home(request):
    return render(request, "converter/home.html", {
        "usage": usage_for(request),
        "families": FAMILIES,
        "tools": TOOLS,
        "limits": settings.PLAN_LIMITS,
    })


def pricing(request):
    return render(request, "converter/pricing.html", {
        "limits": settings.PLAN_LIMITS,
        "pro_price": settings.PRO_PRICE_USDT,
        "pro_days": settings.PRO_DURATION_DAYS,
    })


@require_GET
def api_quota(request):
    return JsonResponse(usage_for(request))


@require_POST
@ratelimit("authorize", json=True)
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


def legal(request, page):
    titles = {
        "mentions-legales": "Mentions légales",
        "cgu": "Conditions générales d'utilisation",
        "confidentialite": "Politique de confidentialité",
        "contact": "Contact",
    }
    return render(request, f"legal/{page}.html", {
        "title": titles[page],
        "limits": settings.PLAN_LIMITS,
        "retention_days": settings.CONVERSION_RETENTION_DAYS,
    })


@require_GET
def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /api/",
        "Disallow: /compte/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")
