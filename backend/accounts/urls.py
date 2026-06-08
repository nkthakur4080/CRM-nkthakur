from django.urls import path

from accounts.views import (
    ChangePasswordView,
    CurrentUserView,
    InvitationDetailView,
    InvitationListCreateView,
    InvitationResendView,
    InvitationRevokeView,
    LoginView,
    MembershipListView,
    MembershipUpdateDeleteView,
    LogoutView,
    SignupView,
    TeamView,
)

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("signup/", SignupView.as_view(), name="signup"),
    path("me/", CurrentUserView.as_view(), name="me"),
    path("team/", TeamView.as_view(), name="team"),
    path("invitations/", InvitationListCreateView.as_view(), name="invitations"),
    path("invitations/<str:token>/", InvitationDetailView.as_view(), name="invitation-detail"),
    path("invitations/manage/<int:invitation_id>/revoke/", InvitationRevokeView.as_view(), name="invitation-revoke"),
    path("invitations/manage/<int:invitation_id>/resend/", InvitationResendView.as_view(), name="invitation-resend"),
    path("members/", MembershipListView.as_view(), name="members"),
    path("members/<int:membership_id>/", MembershipUpdateDeleteView.as_view(), name="member-detail"),
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
