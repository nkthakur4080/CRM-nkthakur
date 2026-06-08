import secrets
from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.emails import send_portal_invitation_email
from companies.models import Company
from contacts.models import Contact
from organizations.models import OrganizationInvitation, OrganizationMembership
from organizations.services import get_membership_for_request, is_portal_membership


def can_manage_organization_people(membership):
    return bool(
        membership
        and membership.role in {
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.MANAGER,
            OrganizationMembership.Role.SALES,
        }
    )


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField()
    new_password = serializers.CharField(min_length=8)


class InvitationSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    contact_name = serializers.SerializerMethodField()

    class Meta:
        model = OrganizationInvitation
        fields = [
            "id",
            "email",
            "role",
            "company",
            "company_name",
            "contact",
            "contact_name",
            "token",
            "status",
            "expires_at",
            "accepted_at",
            "created_at",
        ]
        read_only_fields = ["token", "status", "accepted_at", "created_at"]

    def get_contact_name(self, obj):
        return str(obj.contact) if obj.contact else ""


class InvitationCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    company = serializers.IntegerField(required=False)
    contact = serializers.IntegerField(required=False)
    role = serializers.ChoiceField(choices=[OrganizationMembership.Role.PORTAL], default=OrganizationMembership.Role.PORTAL)


class SignupSerializer(serializers.Serializer):
    token = serializers.CharField()
    username = serializers.CharField()
    password = serializers.CharField(min_length=8)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)


class MembershipSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True)
    contact_name = serializers.SerializerMethodField()

    class Meta:
        model = OrganizationMembership
        fields = [
            "id",
            "user",
            "username",
            "email",
            "role",
            "is_default",
            "company",
            "company_name",
            "contact",
            "contact_name",
            "created_at",
        ]
        read_only_fields = ["id", "user", "username", "email", "is_default", "created_at"]

    def get_contact_name(self, obj):
        return str(obj.contact) if obj.contact else ""


class MembershipUpdateSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=OrganizationMembership.Role.choices, required=False)
    company = serializers.IntegerField(required=False, allow_null=True)
    contact = serializers.IntegerField(required=False, allow_null=True)


class LoginView(APIView):
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, username=serializer.validated_data["username"], password=serializer.validated_data["password"])
        if user is None:
            return Response({"detail": "Invalid credentials"}, status=status.HTTP_400_BAD_REQUEST)
        token, _ = Token.objects.get_or_create(user=user)
        memberships = OrganizationMembership.objects.filter(user=user).select_related("organization")
        organizations = [
            {
                "id": membership.organization_id,
                "name": membership.organization.name,
                "role": membership.role,
                "is_default": membership.is_default,
                "company_id": membership.company_id,
                "contact_id": membership.contact_id,
                "is_portal": membership.role == OrganizationMembership.Role.PORTAL,
            }
            for membership in memberships
        ]
        return Response({"token": token.key, "user": {"id": user.id, "username": user.username, "email": user.email}, "organizations": organizations})


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        memberships = OrganizationMembership.objects.filter(user=request.user).select_related("organization")
        return Response(
            {
                "id": request.user.id,
                "username": request.user.username,
                "email": request.user.email,
                "organizations": [
                    {
                        "id": membership.organization_id,
                        "name": membership.organization.name,
                        "role": membership.role,
                        "is_default": membership.is_default,
                        "company_id": membership.company_id,
                        "contact_id": membership.contact_id,
                        "is_portal": membership.role == OrganizationMembership.Role.PORTAL,
                    }
                    for membership in memberships
                ],
            }
        )


class TeamView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        selected_org_id = request.headers.get("X-Organization-Id")
        membership = get_membership_for_request(request.user, selected_org_id=selected_org_id)
        if selected_org_id and membership is None:
            return Response({"detail": "Invalid organization context."}, status=status.HTTP_403_FORBIDDEN)
        if membership is None:
            return Response([])
        if is_portal_membership(membership):
            return Response([])

        team = OrganizationMembership.objects.filter(organization=membership.organization).exclude(role=OrganizationMembership.Role.PORTAL).select_related("user").order_by("user__username")
        return Response(
            [
                {
                    "id": team_member.user_id,
                    "username": team_member.user.username,
                    "email": team_member.user.email,
                    "role": team_member.role,
                }
                for team_member in team
            ]
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        Token.objects.filter(user=request.user).delete()
        token = Token.objects.create(user=request.user)
        return Response({"detail": "Password updated.", "token": token.key})


class InvitationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        membership = get_membership_for_request(request.user, selected_org_id=request.headers.get("X-Organization-Id"))
        if membership is None or is_portal_membership(membership):
            return Response([], status=status.HTTP_200_OK)
        invitations = OrganizationInvitation.objects.filter(organization=membership.organization).select_related("company", "contact")
        return Response(InvitationSerializer(invitations, many=True).data)

    def post(self, request):
        membership = get_membership_for_request(request.user, selected_org_id=request.headers.get("X-Organization-Id"))
        if not can_manage_organization_people(membership):
            return Response({"detail": "You do not have permission to invite portal users."}, status=status.HTTP_403_FORBIDDEN)

        serializer = InvitationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company = None
        contact = None
        if serializer.validated_data.get("company"):
            company = Company.objects.filter(organization=membership.organization, pk=serializer.validated_data["company"]).first()
            if company is None:
                return Response({"detail": "Company must belong to the active organization."}, status=status.HTTP_400_BAD_REQUEST)
        if serializer.validated_data.get("contact"):
            contact = Contact.objects.filter(organization=membership.organization, pk=serializer.validated_data["contact"]).first()
            if contact is None:
                return Response({"detail": "Contact must belong to the active organization."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            invitation = OrganizationInvitation.objects.create(
                organization=membership.organization,
                invited_by=request.user,
                email=serializer.validated_data["email"],
                role=OrganizationMembership.Role.PORTAL,
                company=company,
                contact=contact,
                token=secrets.token_urlsafe(32),
                expires_at=timezone.now() + timedelta(days=7),
            )
            send_portal_invitation_email(
                email=invitation.email,
                organization_name=membership.organization.name,
                token=invitation.token,
                company_name=company.name if company else "",
                contact_name=str(contact) if contact else "",
            )
        return Response(InvitationSerializer(invitation).data, status=status.HTTP_201_CREATED)


class InvitationRevokeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, invitation_id):
        membership = get_membership_for_request(request.user, selected_org_id=request.headers.get("X-Organization-Id"))
        if not can_manage_organization_people(membership):
            return Response({"detail": "You do not have permission to revoke invitations."}, status=status.HTTP_403_FORBIDDEN)
        invitation = OrganizationInvitation.objects.filter(pk=invitation_id, organization=membership.organization).first()
        if invitation is None:
            return Response({"detail": "Invitation not found."}, status=status.HTTP_404_NOT_FOUND)
        if invitation.status == OrganizationInvitation.Status.ACCEPTED:
            return Response({"detail": "Accepted invitations cannot be revoked."}, status=status.HTTP_400_BAD_REQUEST)
        invitation.status = OrganizationInvitation.Status.REVOKED
        invitation.save(update_fields=["status", "updated_at"])
        return Response(InvitationSerializer(invitation).data)


class InvitationResendView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, invitation_id):
        membership = get_membership_for_request(request.user, selected_org_id=request.headers.get("X-Organization-Id"))
        if not can_manage_organization_people(membership):
            return Response({"detail": "You do not have permission to resend invitations."}, status=status.HTTP_403_FORBIDDEN)
        invitation = OrganizationInvitation.objects.filter(pk=invitation_id, organization=membership.organization).first()
        if invitation is None:
            return Response({"detail": "Invitation not found."}, status=status.HTTP_404_NOT_FOUND)
        if invitation.status == OrganizationInvitation.Status.ACCEPTED:
            return Response({"detail": "Accepted invitations cannot be resent."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            invitation.token = secrets.token_urlsafe(32)
            invitation.status = OrganizationInvitation.Status.PENDING
            invitation.expires_at = timezone.now() + timedelta(days=7)
            invitation.save(update_fields=["token", "status", "expires_at", "updated_at"])
            send_portal_invitation_email(
                email=invitation.email,
                organization_name=membership.organization.name,
                token=invitation.token,
                company_name=invitation.company.name if invitation.company else "",
                contact_name=str(invitation.contact) if invitation.contact else "",
            )
        return Response(InvitationSerializer(invitation).data)


class InvitationDetailView(APIView):
    permission_classes = []

    def get(self, request, token):
        invitation = OrganizationInvitation.objects.filter(token=token).select_related("organization", "company", "contact").first()
        if invitation is None:
            return Response({"detail": "Invitation not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            {
                "organization": invitation.organization.name,
                "email": invitation.email,
                "role": invitation.role,
                "company_name": invitation.company.name if invitation.company else "",
                "contact_name": str(invitation.contact) if invitation.contact else "",
                "is_valid": invitation.is_valid,
                "expires_at": invitation.expires_at,
            }
        )


class SignupView(APIView):
    permission_classes = []

    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitation = OrganizationInvitation.objects.filter(token=serializer.validated_data["token"]).select_related("organization", "company", "contact").first()
        if invitation is None or not invitation.is_valid:
            return Response({"detail": "Invitation is invalid or expired."}, status=status.HTTP_400_BAD_REQUEST)

        user_model = get_user_model()
        if user_model.objects.filter(username=serializer.validated_data["username"]).exists():
            return Response({"detail": "Username is already in use."}, status=status.HTTP_400_BAD_REQUEST)
        if user_model.objects.filter(email=invitation.email).exists():
            return Response({"detail": "A user with this email already exists."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            user = user_model.objects.create_user(
                username=serializer.validated_data["username"],
                email=invitation.email,
                password=serializer.validated_data["password"],
                first_name=serializer.validated_data.get("first_name", ""),
                last_name=serializer.validated_data.get("last_name", ""),
            )
            OrganizationMembership.objects.create(
                organization=invitation.organization,
                user=user,
                role=OrganizationMembership.Role.PORTAL,
                is_default=True,
                company=invitation.company,
                contact=invitation.contact,
            )
            invitation.status = OrganizationInvitation.Status.ACCEPTED
            invitation.accepted_at = timezone.now()
            invitation.save(update_fields=["status", "accepted_at", "updated_at"])

        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user": {"id": user.id, "username": user.username, "email": user.email},
                "organizations": [
                    {
                        "id": invitation.organization_id,
                        "name": invitation.organization.name,
                        "role": OrganizationMembership.Role.PORTAL,
                        "is_default": True,
                        "company_id": invitation.company_id,
                        "contact_id": invitation.contact_id,
                        "is_portal": True,
                    }
                ],
            },
            status=status.HTTP_201_CREATED,
        )


class MembershipListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        membership = get_membership_for_request(request.user, selected_org_id=request.headers.get("X-Organization-Id"))
        if not can_manage_organization_people(membership):
            return Response([], status=status.HTTP_200_OK)
        members = OrganizationMembership.objects.filter(organization=membership.organization).select_related("user", "company", "contact").order_by("role", "user__username")
        return Response(MembershipSerializer(members, many=True).data)


class MembershipUpdateDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, membership_id):
        membership = get_membership_for_request(request.user, selected_org_id=request.headers.get("X-Organization-Id"))
        if not can_manage_organization_people(membership):
            return Response({"detail": "You do not have permission to update members."}, status=status.HTTP_403_FORBIDDEN)

        target = OrganizationMembership.objects.filter(pk=membership_id, organization=membership.organization).select_related("user", "company", "contact").first()
        if target is None:
            return Response({"detail": "Member not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = MembershipUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if "role" in serializer.validated_data:
            target.role = serializer.validated_data["role"]
        if "company" in serializer.validated_data:
            target.company = Company.objects.filter(organization=membership.organization, pk=serializer.validated_data["company"]).first() if serializer.validated_data["company"] else None
        if "contact" in serializer.validated_data:
            target.contact = Contact.objects.filter(organization=membership.organization, pk=serializer.validated_data["contact"]).first() if serializer.validated_data["contact"] else None
        if target.role != OrganizationMembership.Role.PORTAL:
            target.company = None
            target.contact = None
        target.save()
        return Response(MembershipSerializer(target).data)

    def delete(self, request, membership_id):
        membership = get_membership_for_request(request.user, selected_org_id=request.headers.get("X-Organization-Id"))
        if not can_manage_organization_people(membership):
            return Response({"detail": "You do not have permission to remove members."}, status=status.HTTP_403_FORBIDDEN)
        target = OrganizationMembership.objects.filter(pk=membership_id, organization=membership.organization).first()
        if target is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if target.user_id == request.user.id:
            return Response({"detail": "You cannot remove your own active membership."}, status=status.HTTP_400_BAD_REQUEST)
        target.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
