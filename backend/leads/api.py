from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response

from activities.services import log_activity
from companies.models import Company
from contacts.models import Contact
from core.viewsets import OrganizationScopedViewSet
from deals.models import Deal
from leads.models import Lead


class LeadSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = Lead
        fields = [
            "id",
            "organization",
            "owner",
            "owner_name",
            "first_name",
            "last_name",
            "email",
            "phone",
            "company_name",
            "source",
            "status",
            "notes",
            "converted_at",
            "converted_contact",
            "converted_company",
            "converted_deal",
            "is_archived",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["organization", "converted_at", "converted_contact", "converted_company", "converted_deal"]


class LeadConvertSerializer(serializers.Serializer):
    deal_name = serializers.CharField(required=False, allow_blank=True)
    deal_value = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)


class LeadViewSet(OrganizationScopedViewSet):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    search_fields = ["first_name", "last_name", "email", "phone", "company_name", "source", "notes"]

    @action(detail=True, methods=["post"])
    def convert(self, request, pk=None):
        lead = self.get_object()
        serializer = LeadConvertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            company = None
            if lead.company_name:
                company, _ = Company.objects.get_or_create(
                    organization=lead.organization,
                    name=lead.company_name,
                    defaults={"owner": lead.owner or request.user},
                )
            contact = None
            if lead.email:
                contact, _ = Contact.objects.get_or_create(
                    organization=lead.organization,
                    email=lead.email,
                    defaults={
                        "owner": lead.owner or request.user,
                        "company": company,
                        "first_name": lead.first_name,
                        "last_name": lead.last_name,
                        "phone": lead.phone,
                    },
                )
            elif lead.first_name:
                contact = Contact.objects.create(
                    organization=lead.organization,
                    owner=lead.owner or request.user,
                    company=company,
                    first_name=lead.first_name,
                    last_name=lead.last_name,
                    phone=lead.phone,
                )

            deal = Deal.objects.create(
                organization=lead.organization,
                owner=lead.owner or request.user,
                company=company,
                contact=contact,
                name=serializer.validated_data.get("deal_name") or f"{lead.first_name} Opportunity",
                value=serializer.validated_data.get("deal_value") or 0,
                stage=Deal.Stage.QUALIFICATION,
                source=lead.source,
            )

            lead.status = Lead.Status.QUALIFIED
            lead.converted_at = timezone.now()
            lead.converted_company = company
            lead.converted_contact = contact
            lead.converted_deal = deal
            lead.save(update_fields=["status", "converted_at", "converted_company", "converted_contact", "converted_deal", "updated_at"])

        log_activity(instance=deal, actor=request.user, verb="converted", description=f"Converted lead {lead} into deal {deal.name}")
        return Response(LeadSerializer(lead, context=self.get_serializer_context()).data, status=status.HTTP_200_OK)
