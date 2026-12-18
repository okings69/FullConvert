from django.contrib.sitemaps.views import sitemap
from django.urls import path, re_path

from . import views
from .sitemaps import StaticSitemap

app_name = "converter"

urlpatterns = [
    path("", views.home, name="home"),
    path("tarifs/", views.pricing, name="pricing"),
    path("api/quota/", views.api_quota, name="api_quota"),
    path("api/autoriser/", views.api_authorize, name="api_authorize"),
    re_path(r"^(?P<page>mentions-legales|cgu|confidentialite|contact)/$", views.legal, name="legal"),
    path("robots.txt", views.robots_txt, name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": {"pages": StaticSitemap}}, name="sitemap"),
]
