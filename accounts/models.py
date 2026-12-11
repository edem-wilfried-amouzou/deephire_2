"""Module accounts/models.py."""

from django.db import models
from django.contrib.auth.models import AbstractUser


def upload_candidate_photo(instance, filename):
    """Construit le chemin de stockage de la photo de profil d'un candidat."""
    ext = filename.split('.')[-1]
    return f"candidates/photos/user_{instance.user.id}.{ext}"

def upload_candidate_cv(instance, filename):
    """Construit le chemin de stockage du CV d'un candidat."""
    ext = filename.split('.')[-1]
    return f"candidates/cvs/user_{instance.user.id}.{ext}"

def upload_recruiter_logo(instance, filename):
    """Upload recruiter logo."""
    ext = filename.split('.')[-1]
    return f"recruteurs/logos/user_{instance.user.id}.{ext}"

class User(AbstractUser):
    """Classe User."""
    ROLE_CANDIDAT = 'CANDIDAT'
    ROLE_RECRUTEUR = 'RECRUTEUR'
    ROLE_ADMIN = 'ADMIN'

    TYPE_UTILISATEUR = [
        (ROLE_CANDIDAT, 'Candidat'),
        (ROLE_RECRUTEUR, 'Recruteur'),
        (ROLE_ADMIN, 'Administrateur'),
    ]

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=TYPE_UTILISATEUR)

    class Meta:
        """Classe Meta."""
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        db_table = 'Utilisateur'


class ProfilCandidat(models.Model):
    """Profil professionnel détaillé d'un candidat."""

    class ChoicesNiveauExperience(models.TextChoices):
        """Classe ChoicesNiveauExperience."""
        DEBUTANT = 'DEBUTANT', 'Débutant'
        INTERMEDIAIRE = 'INTERMEDIAIRE', 'Intermédiaire'
        AVANCE = 'AVANCE', 'Avancé'
        EXPERT = 'EXPERT', 'Expert'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil_candidat')
    photo = models.ImageField(upload_to=upload_candidate_photo, null=True, blank=True)
    cv = models.FileField(upload_to=upload_candidate_cv, null=True, blank=True)

    # --- infos extraites du CV / saisies par le candidat ---
    nom = models.CharField(max_length=100, blank=True)
    prenom = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    localisation = models.CharField(max_length=150, blank=True)
    telephone = models.CharField(max_length=30, blank=True)
    email_cv = models.EmailField(blank=True)
    niveau_experience = models.CharField(max_length=100, choices=ChoicesNiveauExperience.choices, blank=True)

    # --- listes (gardées en JSON car ce sont des tableaux, pas des valeurs simples) ---
    competences = models.JSONField(default=list, blank=True)
    experiences = models.JSONField(default=list, blank=True)
    formations = models.JSONField(default=list, blank=True)
    langues = models.JSONField(default=list, blank=True)
    embedding = models.JSONField(default=list, blank=True)
    
    # --- suivi du traitement du CV ---
    cv_processing = models.BooleanField(default=False)
    cv_processing_task_id = models.CharField(max_length=255, null=True, blank=True)
    cv_uploaded_at = models.DateTimeField(null=True, blank=True)
    cv_error = models.TextField(null=True, blank=True)
    profile_completed = models.BooleanField(default=False)

    class Meta:
        """Classe Meta."""
        verbose_name = 'Profil Candidat'
        verbose_name_plural = 'Profils Candidats'
        db_table = 'ProfilCandidat'

    # --- raccourcis KYC (le dossier lui-même vit dans l'app kyc) ---
    @property
    def dossier_kyc_or_none(self):
        """Renvoie le dossier KYC lié au candidat s'il existe."""
        return getattr(self, 'dossier_kyc', None)

    @property
    def statut_kyc(self):
        """Retourne l'état métier courant du dossier KYC du candidat."""
        dossier = self.dossier_kyc_or_none
        return dossier.statut if dossier else None

    @property
    def kyc_valide(self):
        """Indique si le candidat dispose d'un dossier KYC validé."""
        return self.statut_kyc == 'VALIDE'

    # --- raccourci Réputation (Module 7) ---
    @property
    def reputation_moyenne(self):
        """Calcule la note moyenne reçue par le candidat sur les évaluations."""
        from django.db.models import Avg
        from ratings.models import Notation
        return Notation.objects.filter(candidature__candidat=self).aggregate(m=Avg('note'))['m']

    @property
    def nombre_notations(self):
        """Retourne le nombre de notes collectées pour ce candidat."""
        from ratings.models import Notation
        return Notation.objects.filter(candidature__candidat=self).count()

    def save(self, *args, **kwargs):
        """Met à jour le drapeau de complétion du profil avant persistance."""
        bio_valide = bool(self.bio and self.bio.strip())
        loc_valide = bool(self.localisation and self.localisation.strip())
        photo_valide = bool(self.photo)
        json_valides = all([self.competences, self.experiences, self.formations, self.langues])

        self.profile_completed = all([
            self.nom, self.prenom, self.telephone,
            bio_valide, loc_valide, photo_valide, json_valides
        ])
        super().save(*args, **kwargs)

    @property
    def completion_score(self):
        """Retourne un pourcentage de complétion du profil candidat."""
        checks = [
            bool(self.nom and self.nom.strip()),
            bool(self.prenom and self.prenom.strip()),
            bool(self.telephone and self.telephone.strip()),
            bool(self.bio and self.bio.strip()),
            bool(self.localisation and self.localisation.strip()),
            bool(self.photo),
            bool(self.cv),
            bool(self.niveau_experience),
            bool(self.competences),
            bool(self.experiences),
            bool(self.formations),
            bool(self.langues),
        ]
        return int(round(sum(checks) * 100 / len(checks)))

    def __str__(self):
        """Représentation lisible du profil candidat pour l'admin et les logs."""
        return f"Profil Candidat - {self.user.username} (Complété : {self.profile_completed})"



class ProfilRecruteur(models.Model):
    """Profil entreprise d'un recruteur."""

    SECTEUR_CHOICES = [
        ("INFORMATIQUE", "Informatique / Tech"),
        ("FINANCE", "Finance / Banque"),
        ("SANTE", "Santé"),
        ("EDUCATION", "Éducation"),
        ("COMMERCE", "Commerce / Distribution"),
        ("INDUSTRIE", "Industrie"),
        ("AUTRE", "Autre"),
    ]

    FORME_JURIDIQUE_CHOICES = [
        ("SARL", "SARL"),
        ("SA", "SA"),
        ("SAS", "SAS"),
        ("SASU", "SASU"),
        ("EI", "Entreprise Individuelle"),
        ("EURL", "EURL"),
        ("AUTRE", "Autre"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil_recruteur')

    # --- Identité ---
    logo = models.ImageField(upload_to=upload_recruiter_logo, null=True, blank=True)
    raison_sociale = models.CharField(max_length=200, blank=True, help_text="Nom légal de l'entreprise")
    nom_commercial = models.CharField(max_length=200, blank=True, help_text="Nom commercial / marque, si différent")
    description = models.TextField(blank=True)
    secteur = models.CharField(max_length=20, choices=SECTEUR_CHOICES, blank=True)
    site_web = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)

    # --- Informations légales ---
    numero_immatriculation = models.CharField(max_length=50, blank=True, help_text="SIREN, SIRET ou RCCM selon le pays")
    numero_fiscal = models.CharField(max_length=50, blank=True, help_text="NIF ou n° de TVA intracommunautaire")
    forme_juridique = models.CharField(max_length=20, choices=FORME_JURIDIQUE_CHOICES, blank=True)
    capital_social = models.CharField(max_length=100, blank=True, help_text="Montant et devise, ex: 10 000 000 FCFA")
    adresse_siege = models.TextField(blank=True)

    # --- Contact ---
    telephone_contact = models.CharField(max_length=30, blank=True)
    email_contact = models.EmailField(blank=True)

    class Meta:
        """Classe Meta."""
        verbose_name = 'Profil Recruteur'
        verbose_name_plural = 'Profils Recruteurs'
        db_table = 'ProfilRecruteur'

    @property
    def completion_score(self):
        """Calcule un pourcentage de complétion du profil recruteur.

        Les critères ciblés correspondent aux informations minimales nécessaires
        pour faire apparaître une entreprise crédible et publier des offres.
        """
        checks = [
            bool(self.raison_sociale and self.raison_sociale.strip()),
            bool(self.nom_commercial and self.nom_commercial.strip()),
            bool(self.description and self.description.strip()),
            bool(self.secteur and self.secteur.strip()),
            bool(self.site_web and self.site_web.strip()),
            bool(self.linkedin and self.linkedin.strip()),
            bool(self.numero_immatriculation and self.numero_immatriculation.strip()),
            bool(self.numero_fiscal and self.numero_fiscal.strip()),
            bool(self.forme_juridique and self.forme_juridique.strip()),
            bool(self.capital_social and self.capital_social.strip()),
            bool(self.adresse_siege and self.adresse_siege.strip()),
            bool(self.telephone_contact and self.telephone_contact.strip()),
            bool(self.email_contact and self.email_contact.strip()),
            bool(self.logo),
        ]
        return int(round(sum(checks) * 100 / len(checks)))

    @property
    def profile_completed(self):
        """Retourne ``True`` si le profil recruteur est jugé suffisamment complété."""
        return self.completion_score >= 70

    def __str__(self):
        """Méthode spéciale __str__."""
        return self.raison_sociale or self.user.email


class ProfilAdmin(models.Model):
    """Classe ProfilAdmin."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil_admin')

    class Meta:
        """Classe Meta."""
        verbose_name = 'Profil Admin'
        verbose_name_plural = 'Profils Admin'
        db_table = 'ProfilAdmin'