"""Module kyc/apps.py."""

from django.apps import AppConfig


class KycConfig(AppConfig):
    """Classe KycConfig."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kyc'
