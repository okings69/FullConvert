import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class SignupForm(UserCreationForm):
    email = forms.EmailField(label="Adresse e-mail", required=True)

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse.")
        return email


TX_HASH_RE = re.compile(r"^(0x)?[0-9a-fA-F]{64}$")


class UsdtPaymentForm(forms.Form):
    network = forms.CharField(widget=forms.HiddenInput, required=False)
    tx_hash = forms.CharField(
        label="Hash de la transaction (TxID)",
        max_length=80,
        help_text="Copiez-le depuis votre portefeuille ou votre plateforme d'échange après l'envoi.",
        widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}),
    )

    def __init__(self, *args, networks=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.networks = tuple(networks)

    def clean_network(self):
        network = (self.cleaned_data.get("network") or "").strip().upper()
        if not network and self.networks:
            network = self.networks[0]
        if network not in self.networks:
            raise forms.ValidationError("Choisissez un réseau proposé.")
        return network

    def clean(self):
        from .models import UsdtPayment

        data = super().clean()
        tx = (data.get("tx_hash") or "").strip()
        network = data.get("network")
        if "tx_hash" not in data:
            return data
        if not TX_HASH_RE.match(tx):
            self.add_error("tx_hash", "Ce n'est pas un hash de transaction valide (64 caractères hexadécimaux).")
            return data
        digits = tx.lower().removeprefix("0x")
        # Format de chaque réseau : TRON sans préfixe, BNB Smart Chain et Ethereum avec 0x.
        tx = "0x" + digits if network in ("BEP20", "ERC20") else digits
        if UsdtPayment.objects.filter(tx_hash__in=[digits, "0x" + digits]).exists():
            self.add_error("tx_hash", "Cette transaction a déjà été déclarée.")
            return data
        data["tx_hash"] = tx
        return data
