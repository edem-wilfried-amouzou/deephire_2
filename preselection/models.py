"""Module preselection/models.py."""

import uuid
from django.db import models
from jobs.models import JobOffer
from applications.models import Candidature

   
class PreselectionAI(models.Model):
    """Classe PreselectionAI."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    candidature = models.OneToOneField(Candidature, on_delete=models.CASCADE, related_name='resultat_preselection')
    resultat = models.TextField(blank=True, null=True)
    motif_rejet = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)