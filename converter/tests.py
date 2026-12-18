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
