from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from companies.models import Company
from contacts.models import Contact
from deals.models import Deal
from leads.models import Lead
from notes.models import Note
from organizations.models import Organization, OrganizationInvitation, OrganizationMembership
from tasks.models import Task


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(username="alex", email="alex@example.com", password="secret123")


@pytest.fixture
def manager(db):
    return get_user_model().objects.create_user(username="manager", email="manager@example.com", password="secret123")


@pytest.fixture
def outsider(db):
    return get_user_model().objects.create_user(username="outsider", email="outsider@example.com", password="secret123")


@pytest.fixture
def organization(db, user, manager):
    organization = Organization.objects.create(name="Acme", slug="acme")
    OrganizationMembership.objects.create(organization=organization, user=user, role=OrganizationMembership.Role.OWNER, is_default=True)
    OrganizationMembership.objects.create(organization=organization, user=manager, role=OrganizationMembership.Role.MANAGER)
    return organization


@pytest.fixture
def auth_client(api_client, user, organization):
    token = Token.objects.create(user=user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}", HTTP_X_ORGANIZATION_ID=str(organization.id))
    return api_client


@pytest.mark.django_db
def test_create_company(auth_client):
    response = auth_client.post("/api/v1/companies/", {"name": "Northwind", "industry": "Software"}, format="json")
    assert response.status_code == 201
    assert Company.objects.filter(name="Northwind").exists()


@pytest.mark.django_db
def test_convert_lead_creates_related_records(auth_client, organization, user):
    lead = Lead.objects.create(
        organization=organization,
        owner=user,
        first_name="Jamie",
        last_name="Lee",
        email="jamie@example.com",
        company_name="Globex",
        source="website",
    )
    response = auth_client.post(f"/api/v1/leads/{lead.id}/convert/", {"deal_name": "Globex Renewal", "deal_value": "25000.00"}, format="json")
    lead.refresh_from_db()
    assert response.status_code == 200
    assert Contact.objects.filter(email="jamie@example.com", organization=organization).exists()
    assert Company.objects.filter(name="Globex", organization=organization).exists()
    assert Deal.objects.filter(name="Globex Renewal", organization=organization).exists()
    assert lead.converted_deal is not None


@pytest.mark.django_db
def test_closed_won_requires_high_probability(auth_client):
    response = auth_client.post(
        "/api/v1/deals/",
        {"name": "Expansion", "stage": Deal.Stage.CLOSED_WON, "probability": 50, "value": "5000.00"},
        format="json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_team_endpoint_returns_org_members(auth_client):
    response = auth_client.get("/api/v1/auth/team/")
    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["username"] == "alex"


@pytest.mark.django_db
def test_manager_can_delete_company(api_client, organization, manager):
    company = Company.objects.create(organization=organization, owner=manager, name="Delete Me")
    token = Token.objects.create(user=manager)
    api_client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}", HTTP_X_ORGANIZATION_ID=str(organization.id))
    response = api_client.delete(f"/api/v1/companies/{company.id}/")
    assert response.status_code == 204


@pytest.mark.django_db
def test_invalid_org_header_is_rejected_for_team_endpoint(api_client, user, organization):
    token = Token.objects.create(user=user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}", HTTP_X_ORGANIZATION_ID="999999")
    response = api_client.get("/api/v1/auth/team/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_cross_org_owner_assignment_is_rejected(auth_client, outsider):
    response = auth_client.post("/api/v1/companies/", {"name": "Bad Owner", "owner": outsider.id}, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_invitation_signup_creates_portal_membership(api_client, organization, user):
    company = Company.objects.create(organization=organization, owner=user, name="Portal Co")
    contact = Contact.objects.create(organization=organization, owner=user, company=company, first_name="Portal", email="portal@example.com")
    invitation = OrganizationInvitation.objects.create(
        organization=organization,
        invited_by=user,
        email="portal@example.com",
        role=OrganizationMembership.Role.PORTAL,
        company=company,
        contact=contact,
        token="portal-signup-token",
        expires_at=timezone.now() + timedelta(days=1),
    )
    response = api_client.post(
        "/api/v1/auth/signup/",
        {"token": invitation.token, "username": "portaluser", "password": "secret1234", "first_name": "Port", "last_name": "User"},
        format="json",
    )
    assert response.status_code == 201
    membership = OrganizationMembership.objects.get(user__username="portaluser", organization=organization)
    assert membership.role == OrganizationMembership.Role.PORTAL
    assert membership.company == company
    assert membership.contact == contact


@pytest.mark.django_db
def test_portal_user_only_sees_scoped_records(api_client, organization, user):
    company = Company.objects.create(organization=organization, owner=user, name="Scoped Co")
    other_company = Company.objects.create(organization=organization, owner=user, name="Other Co")
    contact = Contact.objects.create(organization=organization, owner=user, company=company, first_name="Scoped", email="scoped@example.com")
    other_contact = Contact.objects.create(organization=organization, owner=user, company=other_company, first_name="Other", email="other@example.com")
    scoped_deal = Deal.objects.create(organization=organization, owner=user, company=company, contact=contact, name="Scoped Deal")
    other_deal = Deal.objects.create(organization=organization, owner=user, company=other_company, contact=other_contact, name="Other Deal")
    scoped_lead = Lead.objects.create(organization=organization, owner=user, first_name="Scoped", email=contact.email, company_name=company.name)
    Lead.objects.create(organization=organization, owner=user, first_name="Other", email=other_contact.email, company_name=other_company.name)
    scoped_task = Task.objects.create(organization=organization, owner=user, title="Scoped Task", company=company, contact=contact, deal=scoped_deal)
    Task.objects.create(organization=organization, owner=user, title="Other Task", company=other_company, contact=other_contact, deal=other_deal)
    scoped_note = Note.objects.create(organization=organization, owner=user, body="Scoped Note", company=company, contact=contact, deal=scoped_deal)
    Note.objects.create(organization=organization, owner=user, body="Other Note", company=other_company, contact=other_contact, deal=other_deal)

    portal_user = get_user_model().objects.create_user(username="portalviewer", email="viewer@example.com", password="secret123")
    OrganizationMembership.objects.create(organization=organization, user=portal_user, role=OrganizationMembership.Role.PORTAL, company=company, contact=contact, is_default=True)
    token = Token.objects.create(user=portal_user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}", HTTP_X_ORGANIZATION_ID=str(organization.id))

    contacts_response = api_client.get("/api/v1/contacts/")
    deals_response = api_client.get("/api/v1/deals/")
    leads_response = api_client.get("/api/v1/leads/")
    tasks_response = api_client.get("/api/v1/tasks/")
    notes_response = api_client.get("/api/v1/notes/")

    assert contacts_response.status_code == 200
    assert [item["id"] for item in contacts_response.json()["results"]] == [contact.id]
    assert [item["id"] for item in deals_response.json()["results"]] == [scoped_deal.id]
    assert [item["id"] for item in leads_response.json()["results"]] == [scoped_lead.id]
    assert [item["id"] for item in tasks_response.json()["results"]] == [scoped_task.id]
    assert [item["id"] for item in notes_response.json()["results"]] == [scoped_note.id]


@pytest.mark.django_db
def test_invitation_can_be_resent_and_revoked(auth_client, organization, user):
    invitation = OrganizationInvitation.objects.create(
        organization=organization,
        invited_by=user,
        email="invitee@example.com",
        role=OrganizationMembership.Role.PORTAL,
        token="old-token",
        expires_at=timezone.now() + timedelta(days=1),
    )
    resend_response = auth_client.post(f"/api/v1/auth/invitations/manage/{invitation.id}/resend/")
    invitation.refresh_from_db()
    assert resend_response.status_code == 200
    assert invitation.token != "old-token"
    assert invitation.status == OrganizationInvitation.Status.PENDING

    revoke_response = auth_client.post(f"/api/v1/auth/invitations/manage/{invitation.id}/revoke/")
    invitation.refresh_from_db()
    assert revoke_response.status_code == 200
    assert invitation.status == OrganizationInvitation.Status.REVOKED


@pytest.mark.django_db
def test_members_endpoint_lists_and_updates_members(auth_client, organization, manager, user):
    company = Company.objects.create(organization=organization, owner=user, name="Portal Scoped")
    contact = Contact.objects.create(organization=organization, owner=user, company=company, first_name="Portal", email="portal-edit@example.com")
    portal_user = get_user_model().objects.create_user(username="portaledit", email="portaledit@example.com", password="secret123")
    portal_membership = OrganizationMembership.objects.create(
        organization=organization,
        user=portal_user,
        role=OrganizationMembership.Role.PORTAL,
        company=company,
        contact=contact,
    )

    list_response = auth_client.get("/api/v1/auth/members/")
    assert list_response.status_code == 200
    assert any(item["username"] == "portaledit" for item in list_response.json())

    update_response = auth_client.patch(
        f"/api/v1/auth/members/{portal_membership.id}/",
        {"role": OrganizationMembership.Role.SUPPORT, "company": None, "contact": None},
        format="json",
    )
    portal_membership.refresh_from_db()
    assert update_response.status_code == 200
    assert portal_membership.role == OrganizationMembership.Role.SUPPORT
    assert portal_membership.company is None
    assert portal_membership.contact is None

    remove_response = auth_client.delete(f"/api/v1/auth/members/{portal_membership.id}/")
    assert remove_response.status_code == 204
