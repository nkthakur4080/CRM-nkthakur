from celery import shared_task
from django.contrib.auth import get_user_model

from reports.api import DashboardView


@shared_task
def build_daily_summary() -> dict:
    user_model = get_user_model()
    sample_user = user_model.objects.first()
    if sample_user is None:
        return {"status": "skipped", "reason": "no users"}
    request = type("Request", (), {"user": sample_user, "headers": {}})()
    response = DashboardView().get(request)
    return {"status": "ok", "summary": response.data}
