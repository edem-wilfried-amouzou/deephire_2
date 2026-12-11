"""Module preselection/services.py."""

from preselection.models import PreselectionAI
from utils.matching import get_score


def _normalize_candidat_level(niveau_experience):
    """ normalize candidat level."""
    if not niveau_experience:
        return None

    mapping = {
        'DEBUTANT': 'JUNIOR',
        'JUNIOR': 'JUNIOR',
        'INTERMEDIAIRE': 'INTERMEDIAIRE',
        'AVANCE': 'SENIOR',
        'SENIOR': 'SENIOR',
        'EXPERT': 'EXPERT',
    }
    return mapping.get(niveau_experience, niveau_experience)


def evaluer_candidature(candidature):
    """Evaluer candidature."""
    offre = candidature.offre
    profil = candidature.candidat  # déjà un ProfilCandidat

    motif = None
    candidat_level = _normalize_candidat_level(getattr(profil, 'niveau_experience', None))
    offre_level = getattr(offre, 'experience_level', None)

    if offre_level == "JUNIOR":
        if candidat_level == "JUNIOR":
            candidature.statut = 'PRESELECTIONNE'
            candidature.save(update_fields=['statut'])
        else:
            candidature.statut = 'REFUSE'
            candidature.save(update_fields=['statut'])
            motif = "Expérience insuffisante pour un niveau JUNIOR"

    elif offre_level == "INTERMEDIAIRE":
        if candidat_level == "JUNIOR":
            candidature.statut = 'REFUSE'
            candidature.save(update_fields=['statut'])
            motif = "Expérience insuffisante (expérience < 2 ans incompatible avec cet offre qui requiert un niveau INTERMEDIAIRE)"
        elif candidat_level == "INTERMEDIAIRE":
            candidature.statut = 'PRESELECTIONNE'
            candidature.save(update_fields=['statut'])
        elif candidat_level == "SENIOR":
            candidature.statut = 'PRESELECTIONNE'
            candidature.save(update_fields=['statut'])
        else:
            candidature.statut = 'REFUSE'
            candidature.save(update_fields=['statut'])
            motif = "Le niveau d'expérience du candidat n'est pas exploitable pour cette offre."

    elif offre_level == "SENIOR":
        if candidat_level == "JUNIOR":
            candidature.statut = 'REFUSE'
            candidature.save(update_fields=['statut'])
            motif = "Expérience insuffisante (expérience < ou = 2 ans incompatible avec cet offre qui requiert un niveau SENIOR)"
        elif candidat_level == "INTERMEDIAIRE":
            candidature.statut = 'EN_REVISION'
            candidature.save(update_fields=['statut'])
            motif = "Expérience insuffisante votre dossier est placé en révision (expérience < 5 ans incompatible avec cet offre qui requiert un niveau SENIOR)"
        elif candidat_level == "SENIOR":
            candidature.statut = 'PRESELECTIONNE'
            candidature.save(update_fields=['statut'])
        elif candidat_level == "EXPERT":
            candidature.statut = 'PRESELECTIONNE'
            candidature.save(update_fields=['statut'])
        else:
            candidature.statut = 'REFUSE'
            candidature.save(update_fields=['statut'])
            motif = "Le niveau d'expérience du candidat n'est pas exploitable pour cette offre."

    elif offre_level == "EXPERT":
        if candidat_level in ["JUNIOR", "INTERMEDIAIRE"]:
            candidature.statut = 'REFUSE'
            candidature.save(update_fields=['statut'])
            motif = "Expérience insuffisante (expérience < 10 ans incompatible avec cet offre qui requiert un niveau EXPERT)"
        elif candidat_level == "SENIOR":
            candidature.statut = 'EN_REVISION'
            candidature.save(update_fields=['statut'])
            motif = "Expérience insuffisante votre dossier est placé en révision (expérience < 10 ans pour un expert)"
        elif candidat_level == "EXPERT":
            candidature.statut = 'PRESELECTIONNE'
            candidature.save(update_fields=['statut'])
        else:
            candidature.statut = 'REFUSE'
            candidature.save(update_fields=['statut'])
            motif = "Le niveau d'expérience du candidat n'est pas exploitable pour cette offre."

    else:
        candidature.statut = 'REFUSE'
        candidature.save(update_fields=['statut'])
        motif = "Le niveau d'expérience de candidat n'est renseigné ou ne correspond pas aux critères de l'offre."

    if candidature.statut != 'REFUSE':
        score = get_score(candidature)
        preselection_score = getattr(offre, 'preselection_score', 50)
        est_eligible = score >= preselection_score
        if not est_eligible:
            candidature.statut = 'REFUSE'
            candidature.save(update_fields=['statut'])
            motif = "Score de présélection insuffisant"

    PreselectionAI.objects.update_or_create(
        candidature=candidature,
        resultat=candidature.statut,
        motif_rejet=motif if candidature.statut == 'REFUSE' else None,
    )
    candidature.save(update_fields=['statut'])
