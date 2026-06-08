from django.contrib import admin

from leads.models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "email", "company_name", "status", "organization", "owner")
    list_filter = ("status", "organization", "is_archived")
    search_fields = ("first_name", "last_name", "email", "company_name", "source")
