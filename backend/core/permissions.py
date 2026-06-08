from rest_framework.permissions import SAFE_METHODS, BasePermission

from organizations.models import OrganizationMembership


class HasOrganizationAccess(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and view.get_organization() is not None)


class CanManageOrganizationData(BasePermission):
    write_roles = {
        OrganizationMembership.Role.OWNER,
        OrganizationMembership.Role.MANAGER,
        OrganizationMembership.Role.SALES,
        OrganizationMembership.Role.SUPPORT,
    }
    delete_roles = {
        OrganizationMembership.Role.OWNER,
        OrganizationMembership.Role.MANAGER,
    }

    def has_permission(self, request, view):
        organization = view.get_organization()
        if organization is None:
            return False
        membership = OrganizationMembership.objects.filter(user=request.user, organization=organization).first()
        if membership is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == "DELETE":
            return membership.role in self.delete_roles
        return membership.role in self.write_roles

    def has_object_permission(self, request, view, obj):
        organization = view.get_organization()
        if organization is None or getattr(obj, "organization_id", None) != organization.id:
            return False
        return self.has_permission(request, view)
