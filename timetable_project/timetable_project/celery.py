"""
Optional Celery integration for asynchronous CSP schedule generation.
Falls back gracefully if Celery is not installed in local dev mode.
"""
import os

try:
    from celery import Celery

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'timetable_project.settings')
    app = Celery('timetable_project')
    app.config_from_object('django.conf:settings', namespace='CELERY')
    app.autodiscover_tasks()
except ImportError:
    app = None
