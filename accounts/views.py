from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from converter.quota import usage_for
from converter.ratelimit import ratelimit

from .forms import SignupForm


@ratelimit("signup")
def signup(request):
    if request.user.is_authenticated:
        return redirect("converter:home")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Bienvenue ! Votre compte gratuit est prêt.")
        return redirect("converter:home")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def account(request):
    return render(request, "accounts/account.html", {"usage": usage_for(request)})
