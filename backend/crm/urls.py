from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from organizations.api import OrganizationViewSet
from companies.api import CompanyViewSet
from contacts.api import ContactViewSet
from leads.api import LeadViewSet
from deals.api import DealViewSet
from tasks.api import TaskViewSet
from notes.api import NoteViewSet
from activities.api import ActivityLogViewSet
from core.health import HealthCheckView
from reports.api import DashboardView

router = DefaultRouter()
router.register("organizations", OrganizationViewSet, basename="organization")
router.register("companies", CompanyViewSet, basename="company")
router.register("contacts", ContactViewSet, basename="contact")
router.register("leads", LeadViewSet, basename="lead")
router.register("deals", DealViewSet, basename="deal")
router.register("tasks", TaskViewSet, basename="task")
router.register("notes", NoteViewSet, basename="note")
router.register("activities", ActivityLogViewSet, basename="activity")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", HealthCheckView.as_view(), name="health"),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/dashboard/", DashboardView.as_view(), name="dashboard"),
    path("api/v1/", include(router.urls)),
]
