"""Module kyc/models.py."""

from django.db import models
from django.conf import settings
from accounts.models import ProfilCandidat, User


def upload_kyc_document_recto(instance, filename):
    """Upload kyc document recto."""
    ext = filename.split('.')[-1]
    return f"Candidat/KYC/Documents/Pieces_recto/{instance.candidat.id}.{ext}"

def upload_kyc_document_verso(instance, filename):
    """Upload kyc document verso."""
    ext = filename.split('.')[-1]
    return f"Candidat/KYC/Documents/Piece_verso/{instance.candidat.id}.{ext}"

def upload_kyc_document_selfi(instance, filename):
    """Upload kyc document selfi."""
    ext = filename.split('.')[-1]
    return f"Candidat/KYC/Documents/Selfie/{instance.candidat.id}.{ext}"


class DossierKYC(models.Model):
    """
    Dossier de vérification d'identité (KYC) d'un candidat.
    Un seul dossier par candidat : une nouvelle soumission écrase les
    documents précédents et remet le dossier en attente de traitement.
    """

    STATUT_EN_ATTENTE = "EN_ATTENTE"
    STATUT_VALIDE = "VALIDE"
    STATUT_REFUSE = "REFUSE"
    STATUT_A_RESSAYER = "A_RESSAYER"


    STATUT_CHOICES = [
        (STATUT_EN_ATTENTE, "En attente"),
        (STATUT_VALIDE, "Validé"),
        (STATUT_REFUSE, "Refusé"),
        (STATUT_A_RESSAYER, "À ressayer"),
    ]

    candidat = models.OneToOneField(ProfilCandidat, on_delete=models.CASCADE, related_name="dossier_kyc")
    piece_recto = models.FileField(upload_to=upload_kyc_document_recto)
    piece_verso = models.FileField(upload_to=upload_kyc_document_verso)
    selfie = models.FileField(upload_to=upload_kyc_document_selfi)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default=STATUT_EN_ATTENTE)
    motif_refus = models.TextField(blank=True, null=True)
    date_soumission = models.DateTimeField(auto_now_add=True)
    date_traitement = models.DateTimeField(null=True, blank=True)
    traite_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="dossiers_kyc_traites"
    )

    class Meta:
        """Classe Meta."""
        verbose_name = "Dossier KYC"
        verbose_name_plural = "Dossiers KYC"
        db_table = "DossierKYC"
        ordering = ["-date_soumission"]

    def __str__(self):
        """Méthode spéciale __str__."""
        return f"KYC {self.candidat} ({self.get_statut_display()})"

    def resoumettre(self, piece_recto, piece_verso, selfie):
        """Remplace les documents et remet le dossier en attente."""
        self.piece_recto = piece_recto
        self.piece_verso = piece_verso
        self.selfie = selfie
        self.statut = self.STATUT_EN_ATTENTE
        self.motif_refus = None
        self.date_traitement = None
        self.traite_par = None
        self.save()

    def valider(self, admin_user):
        """Valider."""
        from django.utils import timezone
        self.statut = self.STATUT_VALIDE
        self.motif_refus = None
        self.date_traitement = timezone.now()
        self.traite_par = admin_user
        self.save(update_fields=["statut", "motif_refus", "date_traitement", "traite_par"])

    def refuser(self, admin_user, motif=""):
        """Refuser."""
        from django.utils import timezone
        self.statut = self.STATUT_REFUSE
        self.motif_refus = motif
        self.date_traitement = timezone.now()
        self.traite_par = admin_user
        self.save(update_fields=["statut", "motif_refus", "date_traitement", "traite_par"])
