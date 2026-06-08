from django.contrib import admin

from organizations.models import Organization, OrganizationInvitation, OrganizationMembership


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    search_fields = ("name", "slug")


@admin.register(OrganizationMembership)
class OrganizationMembershipAdmin(admin.ModelAdmin):
    list_display = ("organization", "user", "role", "is_default", "created_at")
    list_filter = ("role", "is_default")
    search_fields = ("organization__name", "user__username", "user__email")


@admin.register(OrganizationInvitation)
class OrganizationInvitationAdmin(admin.ModelAdmin):
    list_display = ("email", "organization", "role", "company", "contact", "status", "expires_at")
    list_filter = ("role", "status", "organization")
    search_fields = ("email", "organization__name", "company__name")
