"""Module dashboard/apps.py."""

from django.apps import AppConfig


class DashboardConfig(AppConfig):
    """Classe DashboardConfig."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dashboard'
