"""Module jobs/apps.py."""

from django.apps import AppConfig


class JobsConfig(AppConfig):
    """Classe JobsConfig."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'jobs'
