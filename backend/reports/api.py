from django.db.models import Count, Sum
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from activities.models import ActivityLog
from companies.models import Company
from contacts.models import Contact
from deals.models import Deal
from django.db.models import Q
from leads.models import Lead
from organizations.services import get_membership_for_request, is_portal_membership
from tasks.models import Task


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        selected_org_id = request.headers.get("X-Organization-Id")
        membership = get_membership_for_request(request.user, selected_org_id=selected_org_id)
        if selected_org_id and membership is None:
            return Response({"detail": "Invalid organization context."}, status=403)
        organization_id = membership.organization_id if membership else None
        company_scope = membership.company if membership else None
        contact_scope = membership.contact if membership else None

        company_qs = Company.objects.filter(organization_id=organization_id)
        contact_qs = Contact.objects.filter(organization_id=organization_id)
        lead_qs = Lead.objects.filter(organization_id=organization_id)
        deal_qs = Deal.objects.filter(organization_id=organization_id)
        task_qs = Task.objects.filter(organization_id=organization_id)
        activity_qs = ActivityLog.objects.filter(organization_id=organization_id)

        if is_portal_membership(membership):
            company_qs = company_qs.filter(pk=company_scope.pk) if company_scope else company_qs.none()
            contact_query = Q()
            if company_scope:
                contact_query |= Q(company=company_scope)
            if contact_scope:
                contact_query |= Q(pk=contact_scope.pk)
            contact_qs = contact_qs.filter(contact_query).distinct() if contact_query else contact_qs.none()

            lead_query = Q()
            if company_scope:
                lead_query |= Q(company_name=company_scope.name) | Q(converted_company=company_scope)
            if contact_scope:
                lead_query |= Q(email=contact_scope.email) | Q(converted_contact=contact_scope)
            lead_qs = lead_qs.filter(lead_query).distinct() if lead_query else lead_qs.none()

            deal_query = Q()
            if company_scope:
                deal_query |= Q(company=company_scope)
            if contact_scope:
                deal_query |= Q(contact=contact_scope)
            deal_qs = deal_qs.filter(deal_query).distinct() if deal_query else deal_qs.none()

            task_query = Q()
            if company_scope:
                task_query |= Q(company=company_scope) | Q(deal__company=company_scope) | Q(contact__company=company_scope) | Q(lead__company_name=company_scope.name)
            if contact_scope:
                task_query |= Q(contact=contact_scope) | Q(deal__contact=contact_scope) | Q(lead__email=contact_scope.email)
            task_qs = task_qs.filter(task_query).distinct() if task_query else task_qs.none()

            activity_qs = activity_qs.filter(
                Q(subject_type="company", subject_id=company_scope.pk if company_scope else None)
                | Q(subject_type="contact", subject_id=contact_scope.pk if contact_scope else None)
                | Q(subject_type="deal", subject_id__in=deal_qs.values_list("id", flat=True))
                | Q(subject_type="lead", subject_id__in=lead_qs.values_list("id", flat=True))
                | Q(subject_type="task", subject_id__in=task_qs.values_list("id", flat=True))
                | Q(subject_type="note", subject_id__in=[])
            ).distinct()

        return Response(
            {
                "counts": {
                    "companies": company_qs.count(),
                    "contacts": contact_qs.count(),
                    "leads": lead_qs.count(),
                    "deals": deal_qs.count(),
                    "tasks_open": task_qs.exclude(status=Task.Status.DONE).count(),
                },
                "pipeline": list(
                    deal_qs
                    .values("stage")
                    .annotate(total=Count("id"), value=Sum("value"))
                    .order_by("stage")
                ),
                "recent_activity": list(
                    activity_qs.select_related("actor")[:10].values(
                        "id", "verb", "description", "subject_type", "subject_id", "created_at", "actor__username"
                    )
                ),
            }
        )
