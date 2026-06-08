from django.conf import settings
from django.db import models

from core.models import OrganizationScopedModel


class Task(OrganizationScopedModel):
    class Status(models.TextChoices):
        TODO = "todo", "To Do"
        IN_PROGRESS = "in_progress", "In Progress"
        DONE = "done", "Done"

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    due_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.TODO)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True, related_name="assigned_tasks")
    lead = models.ForeignKey("leads.Lead", on_delete=models.CASCADE, blank=True, null=True, related_name="tasks")
    deal = models.ForeignKey("deals.Deal", on_delete=models.CASCADE, blank=True, null=True, related_name="tasks")
    contact = models.ForeignKey("contacts.Contact", on_delete=models.CASCADE, blank=True, null=True, related_name="tasks")
    company = models.ForeignKey("companies.Company", on_delete=models.CASCADE, blank=True, null=True, related_name="tasks")

    class Meta:
        ordering = ["status", "due_date", "-created_at"]

    def __str__(self) -> str:
        return self.title
