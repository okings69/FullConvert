import json

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

LIMITS = {
    "anon": {"daily": 2, "max_mb": 10, "batch": False, "media": False},
    "free": {"daily": 3, "max_mb": 50, "batch": False, "media": True},
    "pro": {"daily": None, "max_mb": 500, "batch": True, "media": True},
}


@override_settings(PLAN_LIMITS=LIMITS)
class QuotaTests(TestCase):
    def post(self, **data):
        payload = {"category": "image", "source": "png", "target": "jpg", "size_mb": 1, "files": 1}
        payload.update(data)
        return self.client.post(reverse("converter:api_authorize"), json.dumps(payload), content_type="application/json")

    def test_home_and_pages(self):
        for name in ["converter:home", "converter:pricing", "accounts:login", "accounts:signup"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_anon_daily_limit(self):
        self.assertEqual(self.post().status_code, 200)
        self.assertEqual(self.post().status_code, 200)
        r = self.post()
        self.assertEqual(r.status_code, 403)
        self.assertIn("Quota", r.json()["error"])

    def test_anon_no_media_and_size(self):
        self.assertEqual(self.post(category="media").status_code, 403)
        self.assertEqual(self.post(size_mb=11).status_code, 403)

    def test_batch_reserved_to_pro(self):
        user = User.objects.create_user("a", "a@x.fr", "motdepasse-solide-1")
        self.client.force_login(user)
        self.assertEqual(self.post(files=3).status_code, 403)
        user.profile.plan = "pro"
        user.profile.save()
        self.assertEqual(self.post(files=3).status_code, 200)
        self.assertIsNone(self.client.get(reverse("converter:api_quota")).json()["daily"])

    def test_expired_pro_falls_back_to_free(self):
        user = User.objects.create_user("b", "b@x.fr", "motdepasse-solide-1")
        user.profile.plan = "pro"
        user.profile.pro_until = timezone.now() - timezone.timedelta(days=1)
        user.profile.save()
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("converter:api_quota")).json()["plan"], "free")

    def test_invalid_request(self):
        self.assertEqual(self.post(category="nope").status_code, 400)
        r = self.client.post(reverse("converter:api_authorize"), "pas du json", content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_signup_creates_free_profile(self):
        r = self.client.post(reverse("accounts:signup"), {
            "username": "nouveau", "email": "n@x.fr",
            "password1": "un-mot-de-passe-long-9", "password2": "un-mot-de-passe-long-9",
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(User.objects.get(username="nouveau").profile.effective_plan, "free")


class ClientIpTests(TestCase):
    def ip(self, **meta):
        from django.test import RequestFactory

        from .quota import client_ip

        return client_ip(RequestFactory().get("/", **meta))

    def test_forwarded_for_is_ignored(self):
        # Un client ne doit pas pouvoir choisir son IP via X-Forwarded-For.
        self.assertEqual(self.ip(HTTP_X_FORWARDED_FOR="1.2.3.4", REMOTE_ADDR="9.9.9.9"), "9.9.9.9")

    @override_settings(CLIENT_IP_HEADER="HTTP_TRUE_CLIENT_IP")
    def test_trusted_header(self):
        self.assertEqual(self.ip(HTTP_TRUE_CLIENT_IP="5.6.7.8", REMOTE_ADDR="9.9.9.9"), "5.6.7.8")
        # Valeur invalide : on retombe sur REMOTE_ADDR.
        self.assertEqual(self.ip(HTTP_TRUE_CLIENT_IP="pas-une-ip", REMOTE_ADDR="9.9.9.9"), "9.9.9.9")

    def test_spoofed_header_does_not_reset_anon_quota(self):
        url = reverse("converter:api_authorize")
        body = json.dumps({"category": "image", "source": "png", "target": "jpg", "size_mb": 1, "files": 1})
        with override_settings(PLAN_LIMITS=LIMITS):
            for i in range(2):
                self.client.post(url, body, content_type="application/json", HTTP_X_FORWARDED_FOR=f"10.0.0.{i}")
            r = self.client.post(url, body, content_type="application/json", HTTP_X_FORWARDED_FOR="10.0.0.99")
        self.assertEqual(r.status_code, 403)


@override_settings(RATE_LIMITS={"login": (2, 60), "signup": (2, 60), "password_reset": (2, 60), "authorize": (2, 60)})
class RateLimitTests(TestCase):
    def test_login_is_limited(self):
        url = reverse("accounts:login")
        for _ in range(2):
            self.assertEqual(self.client.post(url, {"username": "x", "password": "y"}).status_code, 200)
        self.assertEqual(self.client.post(url, {"username": "x", "password": "y"}).status_code, 429)
        # La page reste consultable en GET.
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_authorize_returns_json_429(self):
        url = reverse("converter:api_authorize")
        body = json.dumps({"category": "image", "source": "png", "target": "jpg", "size_mb": 1, "files": 1})
        for _ in range(2):
            self.client.post(url, body, content_type="application/json")
        r = self.client.post(url, body, content_type="application/json")
        self.assertEqual(r.status_code, 429)
        self.assertIn("Trop de tentatives", r.json()["error"])


class PagesTests(TestCase):
    def test_legal_pages(self):
        for page in ["mentions-legales", "cgu", "confidentialite", "contact"]:
            r = self.client.get(reverse("converter:legal", args=[page]))
            self.assertEqual(r.status_code, 200, page)

    def test_robots_and_sitemap(self):
        r = self.client.get("/robots.txt")
        self.assertContains(r, "Sitemap: http://testserver/sitemap.xml")
        r = self.client.get("/sitemap.xml")
        self.assertContains(r, "http://testserver/tarifs/")
        self.assertContains(r, "http://testserver/cgu/")

    def test_password_reset_sends_email(self):
        from django.core import mail

        User.objects.create_user("c", "c@x.fr", "motdepasse-solide-1")
        r = self.client.post(reverse("accounts:password_reset"), {"email": "c@x.fr"})
        self.assertRedirects(r, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/mot-de-passe/nouveau/", mail.outbox[0].body)


class PurgeTests(TestCase):
    def test_purge_old_conversions(self):
        from django.core.management import call_command

        from .models import Conversion

        old = Conversion.objects.create(category="image", source_format="png", target_format="jpg")
        Conversion.objects.filter(pk=old.pk).update(created_at=timezone.now() - timezone.timedelta(days=200))
        Conversion.objects.create(category="image", source_format="png", target_format="jpg")
        call_command("purge_conversions", days=90, stdout=open("/dev/null", "w"))
        self.assertEqual(Conversion.objects.count(), 1)
