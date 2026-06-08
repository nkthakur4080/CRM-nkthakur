from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from companies.models import Company
from contacts.models import Contact
from deals.models import Deal
from leads.models import Lead
from organizations.models import Organization, OrganizationMembership
from tasks.models import Task


class Command(BaseCommand):
    help = "Seed a demo CRM workspace."

    def handle(self, *args, **options):
        user_model = get_user_model()
        user, created = user_model.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@example.com"},
        )
        if created:
            user.set_password("admin123")
            user.save()

        organization, _ = Organization.objects.get_or_create(name="Demo CRM", slug="demo-crm")
        OrganizationMembership.objects.get_or_create(
            organization=organization,
            user=user,
            defaults={"role": OrganizationMembership.Role.OWNER, "is_default": True},
        )

        company, _ = Company.objects.get_or_create(
            organization=organization,
            name="Northwind Logistics",
            defaults={"owner": user, "industry": "Transportation", "phone": "+91-9876543210"},
        )
        contact, _ = Contact.objects.get_or_create(
            organization=organization,
            email="jane@northwind.example",
            defaults={"owner": user, "company": company, "first_name": "Jane", "last_name": "Cooper", "phone": "+91-9999999999"},
        )
        lead, _ = Lead.objects.get_or_create(
            organization=organization,
            email="mohit@example.com",
            defaults={
                "owner": user,
                "first_name": "Mohit",
                "last_name": "Sharma",
                "company_name": "Skyline Retail",
                "source": "Referral",
                "status": Lead.Status.NEW,
            },
        )
        Deal.objects.get_or_create(
            organization=organization,
            name="Northwind Expansion",
            defaults={"owner": user, "company": company, "contact": contact, "stage": Deal.Stage.PROPOSAL, "value": 150000, "probability": 70},
        )
        Task.objects.get_or_create(
            organization=organization,
            title="Call Skyline Retail",
            defaults={"owner": user, "assigned_to": user, "lead": lead, "status": Task.Status.TODO},
        )
        self.stdout.write(self.style.SUCCESS("Demo CRM data created. Username: admin Password: admin123"))
