from django.contrib import admin

from companies.models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "phone", "organization", "owner", "is_archived")
    list_filter = ("industry", "organization", "is_archived")
    search_fields = ("name", "website", "phone", "industry")
