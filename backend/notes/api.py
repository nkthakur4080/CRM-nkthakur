from rest_framework import serializers

from core.viewsets import OrganizationScopedViewSet
from notes.models import Note


class NoteSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = Note
        fields = [
            "id",
            "organization",
            "owner",
            "owner_name",
            "lead",
            "deal",
            "contact",
            "company",
            "body",
            "is_archived",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["organization"]


class NoteViewSet(OrganizationScopedViewSet):
    queryset = Note.objects.all()
    serializer_class = NoteSerializer
    search_fields = ["body"]
