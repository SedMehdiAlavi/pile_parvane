from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticPagesSitemap(Sitemap):
    protocol = "https"
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return [
            "core:home",
            "core:about",
            "core:contact",
        ]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        if item == "core:home":
            return 1.0

        return 0.7