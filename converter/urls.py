from django.urls import path

from . import views

app_name = "converter"

urlpatterns = [
    path("", views.home, name="home"),
    path("tarifs/", views.pricing, name="pricing"),
    path("api/quota/", views.api_quota, name="api_quota"),
    path("api/autoriser/", views.api_authorize, name="api_authorize"),
]
