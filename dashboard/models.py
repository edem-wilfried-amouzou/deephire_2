"""Module dashboard/models.py."""

from django.db import models
from django.conf import settings


class RapportAdmin(models.Model):
    """Metadonnée d'un rapport généré par l'administration.

    Le rapport garde sa période, son type, le nombre de résultats calculés et
    le PDF associé afin d'être réexploitable depuis le dashboard admin.
    """

    TYPE_CHOICES = [
        ('INSCRIPTIONS', 'Inscriptions'),
        ('CANDIDATURES', 'Candidatures'),
        ('KYC', 'Vérifications KYC'),
        ('OFFRES', 'Offres publiées'),
        ('GLOBAL', 'Rapport global (système entier)'),
    ]

    type_rapport = models.CharField(max_length=20, choices=TYPE_CHOICES)
    date_debut = models.DateField()
    date_fin = models.DateField()
    nombre = models.PositiveIntegerField(default=0)
    fichier_pdf = models.FileField(upload_to='rapports/', null=True, blank=True)
    genere_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    automatique = models.BooleanField(default=False, help_text="Généré automatiquement (tâche planifiée) ou manuellement par un admin")
    date_generation = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Classe Meta."""
        ordering = ['-date_generation']
        verbose_name = 'Rapport'

    def __str__(self):
        """Retourne une description textuelle lisible du rapport."""
        return f"{self.get_type_rapport_display()} — {self.date_debut} au {self.date_fin}"