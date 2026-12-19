"""Réglages Django de FullConvert."""
import os
import sys
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

# Sécurité : le mode debug doit être demandé explicitement (DJANGO_DEBUG=1 en local).
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
TESTING = len(sys.argv) > 1 and sys.argv[1] == "test"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG or TESTING:
        SECRET_KEY = "dev-insecure-change-me"
    else:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY est obligatoire hors mode debug.")
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "accounts",
    "converter",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "converter.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=600
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Kinshasa"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG or TESTING
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}
# Le moteur vidéo (ffmpeg-core.wasm) pèse ~31 Mo : on évite de le recompresser à chaque build.
WHITENOISE_SKIP_COMPRESS_EXTENSIONS = ["wasm", "jpg", "jpeg", "png", "gif", "webp", "zip", "gz", "br"]
WHITENOISE_MIMETYPES = {".wasm": "application/wasm", ".mjs": "text/javascript"}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Cache partagé entre les processus gunicorn (sert à la limitation des tentatives).
# La table est créée par `manage.py createcachetable` (voir build.sh).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "converter:home"
LOGOUT_REDIRECT_URL = "converter:home"

SITE_NAME = os.environ.get("SITE_NAME", "FullConvert")
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "contact@example.com")

# E-mails (mot de passe oublié). Sans EMAIL_HOST, les e-mails sont affichés dans la console.
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
if EMAIL_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", f"{SITE_NAME} <no-reply@example.com>")

# Adresse IP du visiteur : nom de l'en-tête posé par le proxy de confiance.
# Sur Render (Cloudflare devant), "HTTP_TRUE_CLIENT_IP". Vide = REMOTE_ADDR.
# X-Forwarded-For n'est jamais lu : le client peut l'écrire lui-même.
CLIENT_IP_HEADER = os.environ.get("CLIENT_IP_HEADER", "")

# Limitation des tentatives : (nombre maximum, fenêtre en secondes) par IP.
RATE_LIMITS = {
    "login": (10, 15 * 60),
    "signup": (5, 60 * 60),
    "password_reset": (5, 60 * 60),
    "authorize": (60, 60),
    "payment": (10, 60 * 60),
}

# Les traces de conversion (dont l'IP) sont effacées après ce nombre de jours.
CONVERSION_RETENTION_DAYS = int(os.environ.get("CONVERSION_RETENTION_DAYS", "90"))

# Limites par formule. Les fichiers ne quittent jamais le navigateur :
# le serveur ne fait que compter et autoriser.
PLAN_LIMITS = {
    "anon": {"daily": 3, "max_mb": 25, "batch": False, "media": False},
    "free": {"daily": 10, "max_mb": 100, "batch": False, "media": True},
    "pro": {"daily": None, "max_mb": 2048, "batch": True, "media": True},
}

if not DEBUG and not TESTING:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# Paiement de la formule Pro en USDT, vérifié à la main dans /admin/.
# Sans adresse, la page de paiement indique que le paiement est indisponible.
# Une adresse par réseau proposé au client. Un réseau sans adresse n'est pas affiché.
# Valeurs par défaut = adresses de réception du propriétaire ; une variable d'environnement les remplace.
USDT_WALLETS = {
    "TRC20": (os.environ.get("USDT_TRC20_ADDRESS", "").strip() or "TKB7sxYDrVTiTM9KH5TiPyr6cVdyR9NTzG"),
    "BEP20": os.environ.get("USDT_BEP20_ADDRESS", "").strip(),
    "ERC20": (os.environ.get("USDT_ERC20_ADDRESS", "").strip() or "0xca789518613a48480843d093fb6138a5c44efe6d"),
}
# Ancienne configuration (une seule adresse), encore acceptée.
USDT_WALLET_ADDRESS = os.environ.get("USDT_WALLET_ADDRESS", "").strip()
USDT_NETWORK = os.environ.get("USDT_NETWORK", "TRC20").strip().upper()
PRO_PRICE_USDT = os.environ.get("PRO_PRICE_USDT", "10")
PRO_DURATION_DAYS = int(os.environ.get("PRO_DURATION_DAYS", "30"))
