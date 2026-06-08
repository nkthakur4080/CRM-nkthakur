from django.db.models import Q
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated

from activities.models import ActivityLog
from deals.models import Deal
from leads.models import Lead
from tasks.models import Task
from organizations.services import get_membership_for_request, is_portal_membership


class ActivityLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.username", read_only=True)

    class Meta:
        model = ActivityLog
        fields = [
            "id",
            "organization",
            "owner",
            "actor",
            "actor_name",
            "verb",
            "description",
            "subject_type",
            "subject_id",
            "created_at",
        ]


class ActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ActivityLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        selected_org_id = self.request.headers.get("X-Organization-Id")
        membership = get_membership_for_request(self.request.user, selected_org_id=selected_org_id)
        if selected_org_id and membership is None:
            return ActivityLog.objects.none()
        organization_id = membership.organization_id if membership else None
        queryset = ActivityLog.objects.filter(organization_id=organization_id)
        if is_portal_membership(membership):
            deal_ids = Deal.objects.filter(
                organization_id=organization_id
            ).filter(
                Q(company=membership.company) | Q(contact=membership.contact)
            ).values_list("id", flat=True)
            lead_ids = Lead.objects.filter(
                organization_id=organization_id
            ).filter(
                Q(company_name=membership.company.name if membership.company else None)
                | Q(converted_company=membership.company)
                | Q(email=membership.contact.email if membership.contact else None)
                | Q(converted_contact=membership.contact)
            ).values_list("id", flat=True)
            task_ids = Task.objects.filter(
                organization_id=organization_id
            ).filter(
                Q(company=membership.company)
                | Q(contact=membership.contact)
                | Q(deal_id__in=deal_ids)
                | Q(lead_id__in=lead_ids)
            ).values_list("id", flat=True)
            query = Q()
            if membership.company:
                query |= Q(subject_type="company", subject_id=membership.company_id)
            if membership.contact:
                query |= Q(subject_type="contact", subject_id=membership.contact_id)
            query |= Q(subject_type="deal", subject_id__in=deal_ids)
            query |= Q(subject_type="lead", subject_id__in=lead_ids)
            query |= Q(subject_type="task", subject_id__in=task_ids)
            queryset = queryset.filter(query).distinct()
        subject_type = self.request.query_params.get("subject_type")
        subject_id = self.request.query_params.get("subject_id")
        if subject_type:
            queryset = queryset.filter(subject_type=subject_type)
        if subject_id:
            queryset = queryset.filter(subject_id=subject_id)
        return queryset.select_related("actor", "owner", "organization")
