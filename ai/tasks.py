"""Module ai/tasks.py."""

# ai/tasks.py
from celery import shared_task
from django.core.files.storage import default_storage
from django.db import IntegrityError
from django.utils import timezone

from accounts.models import ProfilCandidat, User
from utils.cv_processor import extract_text_from_file, extract_entities_from_cv, vectorize_profile
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_cv_task(self, user_id, cv_file_path):
    """
    Traite un CV en arrière-plan :
    1. Extrait le texte (paragraphes + tableaux + zones de texte flottantes)
    2. Extrait les entités (nom, bio, expériences, formations, langues...)
    3. Met à jour le profil et le vectorise
    4. Marque cv_processing=False dans tous les cas (succès ou échec), pour que
       le frontend (qui poll ce champ) sache que le traitement est terminé.
       En cas d'échec, cv_error contient un message lisible affiché à l'utilisateur.
    """
    profil_candidat = None
    try:
        user = User.objects.get(id=user_id)
        profil_candidat, _ = ProfilCandidat.objects.get_or_create(user=user)

        with default_storage.open(cv_file_path, 'rb') as f:
            text = extract_text_from_file(f)
            logger.info(f"[process_cv_task] Texte extrait ({len(text)} caractères) pour user={user_id}")

            if not text.strip():
                raise ValueError(
                    "Aucun texte n'a pu être extrait de ce fichier. "
                    "Vérifiez qu'il ne s'agit pas d'un CV scanné (image) : seul le texte est supporté."
                )

            extracted = extract_entities_from_cv(text)
            logger.info(f"[process_cv_task] Extraction user={user_id}: "
                        f"competences={len(extracted.get('competences', []))}, "
                        f"experiences={len(extracted.get('experiences', []))}, "
                        f"formations={len(extracted.get('formations', []))}, "
                        f"langues={len(extracted.get('langues', []))}")
            
            
            if extracted.get('nom'):
                profil_candidat.nom = extracted['nom']
            if extracted.get('prenom'):
                profil_candidat.prenom = extracted['prenom']
            if extracted.get('localisation'):
                profil_candidat.localisation = extracted['localisation']
            if extracted.get('telephone'):
                profil_candidat.telephone = extracted['telephone']
            if extracted.get('email'):
                # On NE touche PAS user.email (identifiant de connexion unique) : l'écraser
                # depuis une extraction automatique planterait au moindre email en conflit.
                profil_candidat.email_cv = extracted['email']
            if extracted.get('bio'):
                profil_candidat.bio = extracted['bio']
            if extracted.get('competences'):
                profil_candidat.competences = extracted['competences']
            if extracted.get('experiences'):
                profil_candidat.experiences = extracted['experiences']
            if extracted.get('formations'):
                profil_candidat.formations = extracted['formations']
            if extracted.get('langues'):
                profil_candidat.langues = extracted['langues']

            profil_candidat.embedding = vectorize_profile(profil_candidat)

            profil_candidat.cv_processing = False
            profil_candidat.cv_processing_task_id = None
            profil_candidat.cv_error = None
            profil_candidat.cv_uploaded_at = timezone.now().isoformat()
            profil_candidat.save()

            logger.info(f"[process_cv_task] Profil mis à jour pour user={user_id}")

        default_storage.delete(cv_file_path)
        return True

    except User.DoesNotExist:
        logger.error(f"Utilisateur {user_id} introuvable.")
        return False

    except IntegrityError as e:
        # Erreur permanente (contrainte violée) : inutile de retenter, rien ne changera.
        logger.error(f"Contrainte d'intégrité pour l'utilisateur {user_id}: {e}")
        if profil_candidat:
            profil_candidat.cv_processing = False
            profil_candidat.cv_error = "Erreur interne lors de l'enregistrement du profil."
            profil_candidat.save()
        return False

    except Exception as e:
        logger.error(f"Erreur lors du traitement du CV pour l'utilisateur {user_id}: {e}")
        if self.request.retries >= self.max_retries:
            # Dernière tentative épuisée : on informe le frontend au lieu de le laisser
            # tourner en "cv_processing=True" indéfiniment.
            if profil_candidat:
                profil_candidat.cv_processing = False
                profil_candidat.cv_error = (
                    str(e) if isinstance(e, ValueError)
                    else "Le traitement du CV a échoué. Réessayez avec un autre fichier."
                )
                profil_candidat.save()
            return False
        raise self.retry(exc=e, countdown=60)
