"""Module notifications/models.py."""

import uuid
from django.db import models
from django.conf import settings

class Notification(models.Model):
    """Notification interne transmise à un utilisateur de la plateforme."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    destinataire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    titre = models.CharField(max_length=255)
    message = models.TextField()
    est_lue = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Classe Meta."""
        ordering = ['-created_at']

    def __str__(self):
        """Retourne un libellé lisible pour la notification."""
        return f"{self.titre} ({self.destinataire})"