"""Module ratings/apps.py."""

from django.apps import AppConfig


class RatingsConfig(AppConfig):
    """Classe RatingsConfig."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ratings'
