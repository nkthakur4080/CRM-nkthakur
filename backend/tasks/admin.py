from django.contrib import admin

from tasks.models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "assigned_to", "organization", "owner", "due_date")
    list_filter = ("status", "organization", "is_archived")
    search_fields = ("title", "description")
