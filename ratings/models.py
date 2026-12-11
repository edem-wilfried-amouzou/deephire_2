"""Module ratings/models.py."""

from django.db import models

import uuid
from django.db import models
from django.conf import settings
from applications.models import Candidature

class Notation(models.Model):
    """Classe Notation."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recruteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notations_donnees')
    candidature = models.OneToOneField(Candidature, on_delete=models.CASCADE, related_name='notation')
    note = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    commentaire = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Garantit qu'un recruteur ne note qu'une seule fois la même candidature
        """Classe Meta."""
        unique_together = ('recruteur', 'candidature')

    def __str__(self):
        """Méthode spéciale __str__."""
        return f"Note {self.note}/5 par {self.recruteur.email}"