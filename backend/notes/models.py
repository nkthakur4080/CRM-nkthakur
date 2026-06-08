from django.db import models

from core.models import OrganizationScopedModel


class Note(OrganizationScopedModel):
    body = models.TextField()
    lead = models.ForeignKey("leads.Lead", on_delete=models.CASCADE, blank=True, null=True, related_name="notes_items")
    deal = models.ForeignKey("deals.Deal", on_delete=models.CASCADE, blank=True, null=True, related_name="notes_items")
    contact = models.ForeignKey("contacts.Contact", on_delete=models.CASCADE, blank=True, null=True, related_name="notes_items")
    company = models.ForeignKey("companies.Company", on_delete=models.CASCADE, blank=True, null=True, related_name="notes_items")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.body[:40]
