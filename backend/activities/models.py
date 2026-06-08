from django.conf import settings
from django.db import models

from core.models import OrganizationScopedModel


class ActivityLog(OrganizationScopedModel):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True, related_name="activity_logs")
    verb = models.CharField(max_length=40)
    description = models.TextField()
    subject_type = models.CharField(max_length=40)
    subject_id = models.PositiveIntegerField()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.verb}: {self.description[:40]}"
