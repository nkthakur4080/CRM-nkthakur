from django.contrib import admin

from contacts.models import Contact


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "email", "company", "organization", "owner")
    list_filter = ("organization", "company", "is_archived")
    search_fields = ("first_name", "last_name", "email", "phone")
