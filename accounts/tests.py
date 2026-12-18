from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Profile, UsdtPayment

TX = "a" * 64
ADDRESS = "TXYZabcdefghijklmnopqrstuvwxyz1234"


@override_settings(USDT_WALLET_ADDRESS=ADDRESS, USDT_NETWORK="TRC20", PRO_PRICE_USDT="5", PRO_DURATION_DAYS=30)
class UsdtPaymentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", "alice@example.com", "motdepasse-solide-123")
        self.client.force_login(self.user)
        self.url = reverse("accounts:pay_usdt")

    def test_page_shows_address_and_qr(self):
        r = self.client.get(self.url)
        self.assertContains(r, ADDRESS)
        self.assertContains(r, "<svg")
        self.assertContains(r, "TRC20")

    def test_requires_login(self):
        self.client.logout()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)

    def test_declare_payment(self):
        r = self.client.post(self.url, {"tx_hash": "  " + TX.upper() + " "})
        self.assertRedirects(r, reverse("accounts:account"))
        p = UsdtPayment.objects.get()
        self.assertEqual(p.tx_hash, TX)
        self.assertEqual(p.status, UsdtPayment.STATUS_PENDING)
        self.assertEqual(p.days, 30)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("tronscan.org", mail.outbox[0].body)
        # Pas encore Pro tant que ce n'est pas validé
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.effective_plan, Profile.PLAN_FREE)

    def test_invalid_and_duplicate_hash(self):
        r = self.client.post(self.url, {"tx_hash": "pas-un-hash"})
        self.assertContains(r, "pas un hash de transaction valide")
        other = User.objects.create_user("bob", "bob@example.com", "motdepasse-solide-123")
        UsdtPayment.objects.create(user=other, tx_hash=TX, network="TRC20", amount=5, days=30)
        r = self.client.post(self.url, {"tx_hash": TX})
        self.assertContains(r, "déjà été déclarée")
        self.assertEqual(UsdtPayment.objects.filter(user=self.user).count(), 0)

    def test_one_pending_at_a_time(self):
        UsdtPayment.objects.create(user=self.user, tx_hash=TX, network="TRC20", amount=5, days=30)
        r = self.client.post(self.url, {"tx_hash": "b" * 64})
        self.assertContains(r, "en cours de vérification")
        self.assertEqual(UsdtPayment.objects.count(), 1)

    @override_settings(USDT_WALLET_ADDRESS="")
    def test_no_address_configured(self):
        r = self.client.post(self.url, {"tx_hash": TX})
        self.assertContains(r, "pas encore disponible")
        self.assertFalse(UsdtPayment.objects.exists())

    def test_approve_activates_and_extends_pro(self):
        p = UsdtPayment.objects.create(user=self.user, tx_hash=TX, network="TRC20", amount=5, days=30)
        p.approve()
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.effective_plan, Profile.PLAN_PRO)
        first_end = profile.pro_until
        self.assertAlmostEqual(first_end, timezone.now() + timedelta(days=30), delta=timedelta(minutes=1))
        p.approve()  # deux fois = sans effet
        p2 = UsdtPayment.objects.create(user=self.user, tx_hash="b" * 64, network="TRC20", amount=5, days=30)
        p2.approve()
        profile.refresh_from_db()
        self.assertEqual(profile.pro_until, first_end + timedelta(days=30))

    def test_reject(self):
        p = UsdtPayment.objects.create(user=self.user, tx_hash=TX, network="TRC20", amount=5, days=30)
        p.reject()
        p.refresh_from_db()
        self.assertEqual(p.status, UsdtPayment.STATUS_REJECTED)
        self.assertEqual(Profile.objects.get(user=self.user).effective_plan, Profile.PLAN_FREE)

    def test_admin_action_approves(self):
        admin = User.objects.create_superuser("admin", "admin@example.com", "motdepasse-solide-123")
        self.client.force_login(admin)
        p = UsdtPayment.objects.create(user=self.user, tx_hash=TX, network="TRC20", amount=5, days=30)
        r = self.client.post(reverse("admin:accounts_usdtpayment_changelist"),
                             {"action": "approve_payments", "_selected_action": [p.pk]})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Profile.objects.get(user=self.user).effective_plan, Profile.PLAN_PRO)

    def test_admin_change_status_in_form_approves(self):
        admin = User.objects.create_superuser("admin", "admin@example.com", "motdepasse-solide-123")
        self.client.force_login(admin)
        p = UsdtPayment.objects.create(user=self.user, tx_hash=TX, network="TRC20", amount=5, days=30)
        r = self.client.post(reverse("admin:accounts_usdtpayment_change", args=[p.pk]),
                             {"status": "approved", "note": "ok"})
        self.assertEqual(r.status_code, 302)
        p.refresh_from_db()
        self.assertEqual(p.status, UsdtPayment.STATUS_APPROVED)
        self.assertEqual(Profile.objects.get(user=self.user).effective_plan, Profile.PLAN_PRO)

    def test_pricing_page_links_to_payment(self):
        r = self.client.get(reverse("converter:pricing"))
        self.assertContains(r, "5 USDT")
        self.assertContains(r, self.url)
