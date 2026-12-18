from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticSitemap(Sitemap):
    changefreq = "weekly"

    def items(self):
        return [
            ("converter:home", {}, 1.0),
            ("converter:pricing", {}, 0.8),
            ("converter:legal", {"page": "contact"}, 0.3),
            ("converter:legal", {"page": "mentions-legales"}, 0.1),
            ("converter:legal", {"page": "cgu"}, 0.1),
            ("converter:legal", {"page": "confidentialite"}, 0.1),
        ]

    def location(self, item):
        name, kwargs, _ = item
        return reverse(name, kwargs=kwargs)

    def priority(self, item):
        return item[2]
