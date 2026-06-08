from django.conf import settings
from django.core.mail import send_mail


def build_invitation_link(token: str) -> str:
    return f"{settings.FRONTEND_BASE_URL.rstrip('/')}?invite={token}"


def send_portal_invitation_email(*, email: str, organization_name: str, token: str, company_name: str = "", contact_name: str = "") -> None:
    invite_link = build_invitation_link(token)
    subject = f"You're invited to {organization_name}"

    lines = [f"You've been invited to join {organization_name}."]
    if company_name:
        lines.append(f"Company: {company_name}")
    if contact_name:
        lines.append(f"Contact: {contact_name}")
    lines.extend(
        [
            "",
            "Create your portal account using this link:",
            invite_link,
        ]
    )

    send_mail(
        subject=subject,
        message="\n".join(lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )
