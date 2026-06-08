from rest_framework import serializers

from contacts.models import Contact
from core.viewsets import OrganizationScopedViewSet
from deals.models import Deal


class DealSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True)
    contact_name = serializers.SerializerMethodField()

    class Meta:
        model = Deal
        fields = [
            "id",
            "organization",
            "owner",
            "owner_name",
            "company",
            "company_name",
            "contact",
            "contact_name",
            "name",
            "stage",
            "value",
            "expected_close_date",
            "source",
            "probability",
            "description",
            "is_archived",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["organization"]

    def get_contact_name(self, obj):
        return str(obj.contact) if isinstance(obj.contact, Contact) else ""

    def validate(self, attrs):
        instance = getattr(self, "instance", None)
        stage = attrs.get("stage", instance.stage if instance else None)
        probability = attrs.get("probability", instance.probability if instance else 0)
        if stage == Deal.Stage.CLOSED_WON and probability < 90:
            raise serializers.ValidationError({"probability": "Closed won deals must have at least 90% probability."})
        if stage == Deal.Stage.CLOSED_LOST and probability > 10:
            raise serializers.ValidationError({"probability": "Closed lost deals must have at most 10% probability."})
        return attrs


class DealViewSet(OrganizationScopedViewSet):
    queryset = Deal.objects.select_related("company", "contact")
    serializer_class = DealSerializer
    search_fields = ["name", "source", "description", "company__name", "contact__first_name", "contact__last_name"]
