"""Module jobs/models.py."""

import uuid
import logging

from django.db import models
from django.conf import settings
from django.utils import timezone

from utils.cv_processor import vectorize_job_offer

logger = logging.getLogger(__name__)


class JobOffer(models.Model):
    """
    Classe représentant une offre d'emploi publiée par un recruteur. Elle
    contient des informations sur le poste, les compétences requises, le
    type de contrat, le salaire, la localisation, la date limite de
    candidature, le mode de présélection, le seuil de présélection, si un
    KYC est requis, le statut de l'offre et le recruteur qui l'a publiée.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    title = models.CharField(max_length=200)
    description = models.TextField()
    required_skills = models.JSONField(default=list)

    experience_level = models.CharField(
        max_length=20,
        choices=[
            ("JUNIOR", "Junior"),
            ("INTERMEDIAIRE", "Intermédiaire"),
            ("SENIOR", "Senior"),
            ("EXPERT", "Expert"),
        ],
    )
    contract_type = models.CharField(
        max_length=20,
        choices=[
            ("CDI", "CDI"),
            ("CDD", "CDD"),
            ("STAGE", "Stage"),
            ("ALTERNANCE", "Alternance"),
            ("FREELANCE", "Freelance"),
        ],
    )
    salary = models.CharField(max_length=100, blank=True, null=True)
    location = models.CharField(max_length=100)
    application_deadline = models.DateField()

    selection_mode = models.CharField(
        max_length=20,
        choices=[
            ("MANUEL", "Manuel"),
            ("IA", "IA"),
        ],
        default="MANUEL",
    )
    preselection_score = models.IntegerField(default=50)
    kyc_required = models.BooleanField(default=False)

    status = models.CharField(
        max_length=20,
        choices=[
            ("BROUILLON", "Brouillon"),
            ("PUBLIE", "Publiée"),
            ("SUSPENDUE", "Suspendue"),
            ("CLOTURE", "Clôturée"),
            ("EXPIRE", "Expirée"),
            ("ARCHIVE", "Archivée"),],
        default="BROUILLON",
    )

    recruiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="offres",
    )
    date_creation = models.DateTimeField(auto_now_add=True)

    embedding = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            "Vecteur JobBERT (titre + compétences), calculé à la création/"
            "modification de l'offre pour le matching avec les profils candidats."
        ),
    )

    class Meta:
        """Classe Meta."""
        verbose_name = "Offre d'emploi"
        verbose_name_plural = "Offres d'emploi"
        ordering = ["-date_creation"]

    def __str__(self):
        """Renvoie le libellé lisible de l'offre pour l'administration et les logs."""
        return self.title

    def save(self, *args, **kwargs):
        """Persiste l'offre avec recalcul d'expiration et vectorisation IA."""
        # Mettre à jour le statut en fonction de la date limite
        if self.application_deadline < timezone.now().date() and self.status != "EXPIRE":
            self.status = "EXPIRE"
        # Vectorisation de l'offre (titre + compétences) pour permettre le matching
        # avec les profils candidats. On ne bloque jamais la création de l'offre
        # si la vectorisation échoue : elle sera simplement absente du matching.
        try:
            self.embedding = vectorize_job_offer(self.title, self.required_skills)
        except Exception as e:
            logger.error(f"Erreur lors de la vectorisation de l'offre {self.id}: {e}")

        if self.application_deadline < timezone.now().date() and self.status != "EXPIRE":
            self.status = "EXPIRE"
        super().save(*args, **kwargs)