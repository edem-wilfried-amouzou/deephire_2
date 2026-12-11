"""Module applications/admin.py."""

from django.contrib import admin
from .models import Candidature

@admin.register(Candidature)
class ApplicationAdmin(admin.ModelAdmin):
    """Classe ApplicationAdmin."""
    list_display = (
        'candidat',
        'offre',
        'statut',
        'score_ia',
        'motif_refus',
        'date_candidature',
    )
    search_fields = ['candidat', 'offre', 'score_ia', 'date_candidature']
    ordering = ('date_candidature',)
