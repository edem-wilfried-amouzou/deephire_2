"""Module accounts/apps.py."""

from django.apps import AppConfig



class AccountsAndAuthConfig(AppConfig):
    """Classe AccountsAndAuthConfig."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        """Ready."""
        import accounts.signals
