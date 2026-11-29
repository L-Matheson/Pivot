"""Celery application — shared by worker and beat processes."""

from celery import Celery

from app.core.config import settings

app = Celery("pivot")

app.conf.update(
    broker_url=settings.celery_broker_url,
    result_backend=settings.celery_result_backend,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    worker_hijack_root_logger=False,
)

app.autodiscover_tasks(["app.worker"])

app.conf.beat_schedule = {
    "poll-email-triggers": {
        "task": "app.worker.triggers.poll_email_triggers",
        "schedule": 120.0,
    },
}
