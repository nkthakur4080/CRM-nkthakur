from django.db import models

from core.models import OrganizationScopedModel


class Lead(OrganizationScopedModel):
    class Status(models.TextChoices):
        NEW = "new", "New"
        QUALIFIED = "qualified", "Qualified"
        PROPOSAL = "proposal", "Proposal"
        WON = "won", "Won"
        LOST = "lost", "Lost"

    first_name = models.CharField(max_length=120)
    last_name = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    company_name = models.CharField(max_length=255, blank=True)
    source = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.NEW)
    notes = models.TextField(blank=True)
    converted_at = models.DateTimeField(blank=True, null=True)
    converted_contact = models.ForeignKey("contacts.Contact", on_delete=models.SET_NULL, blank=True, null=True, related_name="converted_from_leads")
    converted_company = models.ForeignKey("companies.Company", on_delete=models.SET_NULL, blank=True, null=True, related_name="converted_from_leads")
    converted_deal = models.ForeignKey("deals.Deal", on_delete=models.SET_NULL, blank=True, null=True, related_name="source_leads")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name or self.email or f"Lead {self.pk}"
