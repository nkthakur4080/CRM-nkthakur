from activities.models import ActivityLog


def log_activity(instance, actor, verb: str, description: str) -> None:
    ActivityLog.objects.create(
        organization=instance.organization,
        owner=getattr(instance, "owner", actor),
        actor=actor,
        verb=verb,
        description=description,
        subject_type=instance.__class__.__name__.lower(),
        subject_id=instance.pk,
    )
