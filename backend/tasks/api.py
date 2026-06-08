from rest_framework import serializers

from core.viewsets import OrganizationScopedViewSet
from tasks.models import Task


class TaskSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.username", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "organization",
            "owner",
            "owner_name",
            "assigned_to",
            "assigned_to_name",
            "lead",
            "deal",
            "contact",
            "company",
            "title",
            "description",
            "due_date",
            "status",
            "is_archived",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["organization"]


class TaskViewSet(OrganizationScopedViewSet):
    queryset = Task.objects.select_related("assigned_to")
    serializer_class = TaskSerializer
    search_fields = ["title", "description"]
