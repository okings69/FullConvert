from decimal import Decimal

import qrcode
import qrcode.image.svg
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.safestring import mark_safe

from converter.quota import usage_for
from converter.ratelimit import ratelimit

from .forms import SignupForm, UsdtPaymentForm
from .models import UsdtPayment
from .payments import NETWORKS, available_wallets


@ratelimit("signup")
def signup(request):
    if request.user.is_authenticated:
        return redirect("converter:home")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Bienvenue ! Votre compte gratuit est prêt.")
        next_url = request.GET.get("next", "")
        if url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
            return redirect(next_url)
        return redirect("converter:home")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def account(request):
    payments = request.user.usdt_payments.all()[:10]
    return render(request, "accounts/account.html", {"usage": usage_for(request), "payments": payments})


def _qr_svg(data):
    img = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2)
    return mark_safe(img.to_string(encoding="unicode"))


@login_required
@ratelimit("payment")
def pay_usdt(request):
    wallets = available_wallets()
    amount = Decimal(settings.PRO_PRICE_USDT)
    pending = request.user.usdt_payments.filter(status=UsdtPayment.STATUS_PENDING).first()

    requested = (request.POST.get("network") or request.GET.get("reseau") or "").upper()
    network = requested if requested in wallets else next(iter(wallets), "")
    address = wallets.get(network, "")

    form = UsdtPaymentForm(request.POST or None, networks=wallets.keys(), initial={"network": network})
    if request.method == "POST" and wallets and not pending and form.is_valid():
        network = form.cleaned_data["network"]
        payment = UsdtPayment.objects.create(
            user=request.user,
            tx_hash=form.cleaned_data["tx_hash"],
            network=network,
            amount=amount,
            days=settings.PRO_DURATION_DAYS,
        )
        send_mail(
            f"[{settings.SITE_NAME}] Paiement USDT à vérifier",
            f"{request.user.username} ({request.user.email}) déclare avoir payé {amount} USDT "
            f"sur {payment.network} à l'adresse {wallets[network]}.\n\nTransaction : {payment.tx_hash}\n"
            f"{payment.explorer_url}\n\n"
            f"Valider : {request.build_absolute_uri(reverse('admin:accounts_usdtpayment_change', args=[payment.pk]))}",
            None,
            [settings.CONTACT_EMAIL],
            fail_silently=True,
        )
        messages.success(request, "Merci ! Votre paiement est en cours de vérification. Pro sera activé dès sa validation.")
        return redirect("accounts:account")
    return render(request, "accounts/pay_usdt.html", {
        "address": address,
        "network": network,
        "network_info": NETWORKS.get(network, {}),
        "networks": [(key, NETWORKS[key]) for key in wallets],
        "amount": amount,
        "days": settings.PRO_DURATION_DAYS,
        "qr": _qr_svg(address) if address else "",
        "pending": pending,
        "form": form,
    })
