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
    tx_hash = forms.CharField(
        label="Hash de la transaction (TxID)",
        max_length=80,
        help_text="Copiez-le depuis votre portefeuille ou votre plateforme d'échange après l'envoi.",
        widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}),
    )

    def clean_tx_hash(self):
        from .models import UsdtPayment

        tx = self.cleaned_data["tx_hash"].strip()
        if not TX_HASH_RE.match(tx):
            raise forms.ValidationError("Ce n'est pas un hash de transaction valide (64 caractères hexadécimaux).")
        tx = tx.lower()
        if UsdtPayment.objects.filter(tx_hash=tx).exists():
            raise forms.ValidationError("Cette transaction a déjà été déclarée.")
        return tx
