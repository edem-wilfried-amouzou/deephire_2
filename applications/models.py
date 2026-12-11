"""Module applications/models.py."""

import uuid
from django.db import models
from jobs.models import JobOffer
from accounts.models import ProfilCandidat


class Candidature(models.Model):
    """
    Représente la candidature d'un candidat à une offre d'emploi.
    Un candidat ne peut postuler qu'une seule fois à une même offre
    (contrainte unique_together offre/candidat).
    """

    STATUT_EN_ATTENTE = "EN_ATTENTE"
    STATUT_PRESELECTIONNE = "PRESELECTIONNE"
    STATUT_ACCEPTE = "ACCEPTE"
    STATUT_REFUSE = "REFUSE"
    STATUT_EN_REVISION = "EN_REVISION"

    STATUT_CHOICES = [
        (STATUT_EN_ATTENTE, "En attente"),
        (STATUT_PRESELECTIONNE, "Présélectionné"),
        (STATUT_ACCEPTE, "Accepté"),
        (STATUT_REFUSE, "Refusé"),
        (STATUT_EN_REVISION, "En révision"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    offre = models.ForeignKey(JobOffer, on_delete=models.CASCADE, related_name="candidatures")
    candidat = models.ForeignKey(ProfilCandidat, on_delete=models.CASCADE, related_name="candidatures")
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default=STATUT_EN_ATTENTE)
    score_ia = models.PositiveSmallIntegerField(
        null=True, blank=True,
        help_text="Score de correspondance (0-100) calculé au moment de la candidature.",
    )
    motif_refus   = models.TextField(blank=True, null=True)
    date_candidature = models.DateTimeField(auto_now_add=True)
    date_maj = models.DateTimeField(auto_now=True)
    

    class Meta:
        """Classe Meta."""
        verbose_name = "Candidature"
        verbose_name_plural = "Candidatures"
        db_table = "Candidature"
        ordering = ["-date_candidature"]
        constraints = [
            models.UniqueConstraint(fields=["offre", "candidat"], name="unique_candidature_offre_candidat")
        ]

    def __str__(self):
        """Méthode spéciale __str__."""
        return f"{self.candidat} -> {self.offre.title} ({self.get_statut_display()})"


    def refuser(self, motif=""):
        """Passe la candidature au statut refusé avec un motif optionnel."""
        self.statut = self.STATUT_REFUSE
        self.motif_refus = motif
        self.save(update_fields=["statut", "motif_refus", "date_maj"])

    def accepter(self):
        """Valide la candidature et le traitement côté processus métier."""
        self.statut = self.STATUT_ACCEPTE
        self.save(update_fields=["statut", "date_maj"])

    def preselectionner(self, motif=""):
        """Place la candidature en présélection IA ou manuelle."""
        self.statut = self.STATUT_PRESELECTIONNE
        self.motif_refus = motif
        champs = ["statut", "date_maj", "motif_refus"] if motif else ["statut", "date_maj"]
        self.save(update_fields=champs)

    def mettre_en_revision(self, motif=""):
        """Remet la candidature en révision pour correction ou contrôle."""
        self.statut = self.STATUT_EN_REVISION
        self.motif_refus = motif
        champs = ["statut", "date_maj", "motif_refus"] if motif else ["statut", "date_maj"]
        self.save(update_fields=champs)