from django.contrib import admin

from notes.models import Note


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("id", "organization", "owner", "created_at")
    list_filter = ("organization", "is_archived")
    search_fields = ("body",)
