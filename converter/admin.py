from django.contrib import admin

from .models import Conversion


@admin.register(Conversion)
class ConversionAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "category", "source_format", "target_format", "size_mb")
    list_filter = ("category", "target_format")
    date_hierarchy = "created_at"
