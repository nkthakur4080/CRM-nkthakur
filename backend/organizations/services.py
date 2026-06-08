from organizations.models import OrganizationMembership


def get_membership_for_request(user, selected_org_id=None):
    memberships = OrganizationMembership.objects.select_related("organization").filter(user=user)
    if not user.is_authenticated:
        return None
    if selected_org_id:
        return memberships.filter(organization_id=selected_org_id).first()
    return memberships.order_by("-is_default", "organization_id").first()


def get_organization_for_request(user, selected_org_id=None):
    membership = get_membership_for_request(user, selected_org_id=selected_org_id)
    return membership.organization if membership else None


def is_portal_membership(membership):
    return bool(membership and membership.role == OrganizationMembership.Role.PORTAL)
