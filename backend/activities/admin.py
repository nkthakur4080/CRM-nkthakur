from django.contrib import admin

from activities.models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("verb", "subject_type", "subject_id", "organization", "actor", "created_at")
    list_filter = ("verb", "subject_type", "organization")
    search_fields = ("description",)
