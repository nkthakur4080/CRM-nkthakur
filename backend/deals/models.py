from django.core.exceptions import ValidationError
from django.db import models

from core.models import OrganizationScopedModel


class Deal(OrganizationScopedModel):
    class Stage(models.TextChoices):
        QUALIFICATION = "qualification", "Qualification"
        DISCOVERY = "discovery", "Discovery"
        PROPOSAL = "proposal", "Proposal"
        NEGOTIATION = "negotiation", "Negotiation"
        CLOSED_WON = "closed_won", "Closed Won"
        CLOSED_LOST = "closed_lost", "Closed Lost"

    name = models.CharField(max_length=255)
    company = models.ForeignKey("companies.Company", on_delete=models.SET_NULL, blank=True, null=True, related_name="deals")
    contact = models.ForeignKey("contacts.Contact", on_delete=models.SET_NULL, blank=True, null=True, related_name="deals")
    stage = models.CharField(max_length=32, choices=Stage.choices, default=Stage.QUALIFICATION)
    value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    expected_close_date = models.DateField(blank=True, null=True)
    source = models.CharField(max_length=120, blank=True)
    probability = models.PositiveSmallIntegerField(default=10)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-updated_at"]

    def clean(self):
        if self.probability < 0 or self.probability > 100:
            raise ValidationError({"probability": "Probability must be between 0 and 100."})

    def __str__(self) -> str:
        return self.name
