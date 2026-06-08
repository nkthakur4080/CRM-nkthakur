from django.contrib import admin

from deals.models import Deal


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ("name", "stage", "value", "probability", "organization", "owner", "expected_close_date")
    list_filter = ("stage", "organization", "is_archived")
    search_fields = ("name", "source", "description")
