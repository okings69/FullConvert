"""Limitation simple du nombre de tentatives par IP, stockée dans le cache Django."""
from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse

from .quota import client_ip


def hit(request, scope):
    """Compte une tentative et renvoie True si la limite est dépassée."""
    limit, window = settings.RATE_LIMITS[scope]
    key = f"rl:{scope}:{client_ip(request)}"
    if cache.add(key, 1, window):
        return False
    try:
        count = cache.incr(key)
    except ValueError:  # la clé a expiré entre-temps
        cache.set(key, 1, window)
        return False
    return count > limit


def ratelimit(scope, methods=("POST",), json=False):
    """Décorateur : refuse avec 429 au-delà de RATE_LIMITS[scope] requêtes par IP."""

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.method in methods and hit(request, scope):
                message = "Trop de tentatives. Réessayez dans quelques minutes."
                if json:
                    return JsonResponse({"ok": False, "error": message}, status=429)
                return HttpResponse(message, status=429, content_type="text/plain; charset=utf-8")
            return view(request, *args, **kwargs)

        return wrapped

    return decorator
