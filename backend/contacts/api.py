from rest_framework import serializers

from contacts.models import Contact
from core.viewsets import OrganizationScopedViewSet


class ContactSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        model = Contact
        fields = [
            "id",
            "organization",
            "owner",
            "owner_name",
            "company",
            "company_name",
            "first_name",
            "last_name",
            "email",
            "phone",
            "job_title",
            "is_archived",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["organization"]


class ContactViewSet(OrganizationScopedViewSet):
    queryset = Contact.objects.select_related("company")
    serializer_class = ContactSerializer
    search_fields = ["first_name", "last_name", "email", "phone", "job_title", "company__name"]
