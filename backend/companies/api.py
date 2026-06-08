from rest_framework import serializers

from companies.models import Company
from core.viewsets import OrganizationScopedViewSet


class CompanySerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = Company
        fields = [
            "id",
            "organization",
            "owner",
            "owner_name",
            "name",
            "website",
            "industry",
            "phone",
            "description",
            "is_archived",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["organization"]


class CompanyViewSet(OrganizationScopedViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    search_fields = ["name", "website", "industry", "phone", "description"]
