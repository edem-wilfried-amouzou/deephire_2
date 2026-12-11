"""Module utils/matching.py."""

# utils/matching.py
from sklearn.metrics.pairwise import cosine_similarity
from core.settings import MATCHING_THRESHOLD
from django.contrib import messages


def get_score(emd_profil, emb_job):
    """Retourne score."""
    return round( cosine_similarity([emd_profil], [emb_job])[0][0] * 100)

def if_match(profil, job):
    """If match."""
    return get_score(profil, job) >= MATCHING_THRESHOLD


def offers_matched(request, profil, offres):
    """Offers matched."""
    resultats = []
    if not profil.embedding:
        messages.info(request, "Complétez votre profil et ajoutez un CV pour voir les offres qui vous correspondent.")
        return resultats
    
    resultats = []
    for offre in offres:
        if offre.embedding and if_match(profil.embedding, offre.embedding):
            resultats.append(offre)

    return resultats