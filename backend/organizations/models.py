from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import TimeStampedModel


class Organization(TimeStampedModel):
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name


class OrganizationMembership(TimeStampedModel):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        MANAGER = "manager", "Manager"
        SALES = "sales", "Sales"
        SUPPORT = "support", "Support"
        PORTAL = "portal", "Portal"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organization_memberships")
    role = models.CharField(max_length=24, choices=Role.choices, default=Role.SALES)
    is_default = models.BooleanField(default=False)
    company = models.ForeignKey("companies.Company", on_delete=models.SET_NULL, blank=True, null=True, related_name="portal_memberships")
    contact = models.ForeignKey("contacts.Contact", on_delete=models.SET_NULL, blank=True, null=True, related_name="portal_memberships")

    class Meta:
        unique_together = ("organization", "user")

    def __str__(self) -> str:
        return f"{self.user} @ {self.organization}"


class OrganizationInvitation(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        EXPIRED = "expired", "Expired"
        REVOKED = "revoked", "Revoked"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="invitations")
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_organization_invitations")
    email = models.EmailField()
    role = models.CharField(max_length=24, choices=OrganizationMembership.Role.choices, default=OrganizationMembership.Role.PORTAL)
    company = models.ForeignKey("companies.Company", on_delete=models.SET_NULL, blank=True, null=True, related_name="invitations")
    contact = models.ForeignKey("contacts.Contact", on_delete=models.SET_NULL, blank=True, null=True, related_name="invitations")
    token = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_valid(self):
        return self.status == self.Status.PENDING and self.expires_at > timezone.now()
