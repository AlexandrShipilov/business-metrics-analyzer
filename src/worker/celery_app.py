import os
from celery import Celery


redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")

celery_app = Celery(
    "bma",
    broker=f"{redis_url}/0",
    backend=f"{redis_url}/1",
    include=["src.worker.tasks"],
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_default_retry_delay=10,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
)
