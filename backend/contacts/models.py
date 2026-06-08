from django.db import models

from core.models import OrganizationScopedModel


class Contact(OrganizationScopedModel):
    company = models.ForeignKey("companies.Company", on_delete=models.SET_NULL, blank=True, null=True, related_name="contacts")
    first_name = models.CharField(max_length=120)
    last_name = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    job_title = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["first_name", "last_name"]
        constraints = [
            models.UniqueConstraint(fields=["organization", "email"], condition=~models.Q(email=""), name="unique_contact_email_per_org")
        ]

    def __str__(self) -> str:
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name or self.email
