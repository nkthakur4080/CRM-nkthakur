from django.db.models import Q
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from activities.services import log_activity
from core.permissions import CanManageOrganizationData, HasOrganizationAccess
from organizations.models import OrganizationMembership
from organizations.services import get_membership_for_request, is_portal_membership


class OrganizationScopedViewSet(viewsets.ModelViewSet):
    permission_classes = [HasOrganizationAccess, CanManageOrganizationData]
    status_filter_field = "status"
    owner_filter_field = "owner_id"
    date_filter_field = "created_at"

    def get_organization(self):
        if not self.request.user.is_authenticated:
            return None
        selected = self.request.headers.get("X-Organization-Id")
        membership = get_membership_for_request(self.request.user, selected_org_id=selected)
        if selected and membership is None:
            return None
        return membership.organization if membership else None

    def get_membership(self):
        if not self.request.user.is_authenticated:
            return None
        return get_membership_for_request(self.request.user, selected_org_id=self.request.headers.get("X-Organization-Id"))

    def apply_portal_scope(self, queryset):
        membership = self.get_membership()
        if not is_portal_membership(membership):
            return queryset

        company = membership.company
        contact = membership.contact
        model_name = queryset.model._meta.model_name

        if model_name == "company":
            return queryset.filter(pk=company.pk) if company else queryset.none()
        if model_name == "contact":
            query = Q()
            if company:
                query |= Q(company=company)
            if contact:
                query |= Q(pk=contact.pk)
            return queryset.filter(query).distinct() if query else queryset.none()
        if model_name == "deal":
            query = Q()
            if company:
                query |= Q(company=company)
            if contact:
                query |= Q(contact=contact)
            return queryset.filter(query).distinct() if query else queryset.none()
        if model_name == "lead":
            query = Q()
            if company:
                query |= Q(company_name=company.name) | Q(converted_company=company)
            if contact:
                query |= Q(email=contact.email) | Q(converted_contact=contact)
            return queryset.filter(query).distinct() if query else queryset.none()
        if model_name == "task":
            query = Q()
            if company:
                query |= Q(company=company) | Q(deal__company=company) | Q(contact__company=company) | Q(lead__company_name=company.name)
            if contact:
                query |= Q(contact=contact) | Q(deal__contact=contact) | Q(lead__email=contact.email)
            return queryset.filter(query).distinct() if query else queryset.none()
        if model_name == "note":
            query = Q()
            if company:
                query |= Q(company=company) | Q(deal__company=company) | Q(contact__company=company) | Q(lead__company_name=company.name)
            if contact:
                query |= Q(contact=contact) | Q(deal__contact=contact) | Q(lead__email=contact.email)
            return queryset.filter(query).distinct() if query else queryset.none()
        return queryset.none()

    def get_queryset(self):
        queryset = self.queryset.filter(organization=self.get_organization()).select_related("organization", "owner")
        queryset = self.apply_portal_scope(queryset)
        owner = self.request.query_params.get("owner")
        status = self.request.query_params.get("status")
        search = self.request.query_params.get("q")
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")

        if owner and self.owner_filter_field:
            queryset = queryset.filter(**{self.owner_filter_field: owner})
        if status and self.status_filter_field:
            queryset = queryset.filter(**{self.status_filter_field: status})
        if search and getattr(self, "search_fields", None):
            clause = Q()
            for field in self.search_fields:
                clause |= Q(**{f"{field}__icontains": search})
            queryset = queryset.filter(clause)
        if date_from and self.date_filter_field:
            queryset = queryset.filter(**{f"{self.date_filter_field}__date__gte": date_from})
        if date_to and self.date_filter_field:
            queryset = queryset.filter(**{f"{self.date_filter_field}__date__lte": date_to})
        return queryset

    def validate_org_scoped_data(self, organization, validated_data):
        for field_name, value in validated_data.items():
            if value is None:
                continue
            if field_name in {"owner", "assigned_to"}:
                if not OrganizationMembership.objects.filter(organization=organization, user=value).exists():
                    raise ValidationError({field_name: "Selected user must belong to the active organization."})
                continue
            related_org_id = getattr(value, "organization_id", None)
            if related_org_id is not None and related_org_id != organization.id:
                raise ValidationError({field_name: "Related record must belong to the active organization."})

    def perform_create(self, serializer):
        organization = self.get_organization()
        self.validate_org_scoped_data(organization, serializer.validated_data)
        owner = serializer.validated_data.get("owner") or self.request.user
        instance = serializer.save(organization=organization, owner=owner)
        log_activity(instance=instance, actor=self.request.user, verb="created", description=f"Created {instance}")

    def perform_update(self, serializer):
        self.validate_org_scoped_data(self.get_organization(), serializer.validated_data)
        instance = serializer.save()
        log_activity(instance=instance, actor=self.request.user, verb="updated", description=f"Updated {instance}")
