"""Module kyc/views.py."""

from django.shortcuts import render

import logging
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, get_object_or_404
from django.views.decorators.http import require_POST
from accounts.models import User, ProfilCandidat
from .models import DossierKYC
from django.db import transaction
logger = logging.getLogger(__name__)
from notifications.views import soumettre_kyc_mail, valider_kyc_mail, refuser_kyc_mail



################## Candidat ############################

@login_required
@require_POST
def soumettre_kyc(request):
    """Le candidat envoie (ou renvoie après refus) ses 3 documents KYC."""
    if request.user.role != User.ROLE_CANDIDAT:
        messages.error(request, "Accès réservé aux candidats.")
        return redirect("dashboard:candidat_kyc")

    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)

    piece_recto = request.FILES.get("piece_recto")
    piece_verso = request.FILES.get("piece_verso")
    selfie = request.FILES.get("selfie")

    dossier = getattr(profil, "dossier_kyc", None)

    # Sur re-soumission (dossier refusé), les fichiers déjà en base sont
    # réutilisés si le candidat n'en renvoie pas de nouveaux.
    if not piece_recto and dossier:
        piece_recto = dossier.piece_recto
    if not piece_verso and dossier:
        piece_verso = dossier.piece_verso
    if not selfie and dossier:
        selfie = dossier.selfie

    if not (piece_recto and piece_verso and selfie):
        messages.error(request, "Merci de fournir les 3 documents (recto, verso et selfie).")
        return redirect("dashboard:candidat_kyc")

    if dossier:
        dossier.resoumettre(piece_recto, piece_verso, selfie)
    else:
        try:
            with transaction.atomic():

                DossierKYC.objects.create(
                    candidat=profil, piece_recto=piece_recto, piece_verso=piece_verso, selfie=selfie
                )
                email_context = {
                    "nom": request.user.get_username(),
                }
                transaction.on_commit(lambda: soumettre_kyc_mail(request.user.email, email_context))
        except ValidationError as e:
            messages.error(request, f"Erreur lors de la soumission des documents : {e}")
            return redirect("dashboard:candidat_kyc")

    messages.success(request, "Documents envoyés. Votre dossier KYC est en cours de vérification.")
    return redirect("dashboard:candidat_kyc")

@login_required
@require_POST
def ressayer_kyc(request):
    """Le candidat renvoie ses documents après un refus."""
    if request.user.role != User.ROLE_CANDIDAT:
        messages.error(request, "Accès réservé aux candidats.")
        return redirect("dashboard:candidat_kyc")

    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)
    dossier = getattr(profil, "dossier_kyc", None)

    if not dossier or dossier.statut != DossierKYC.STATUT_REFUSE:
        messages.error(request, "Aucun dossier KYC refusé à renvoyer.")
        return redirect("dashboard:candidat_kyc")

    dossier.statut = DossierKYC.STATUT_A_RESSAYER
    dossier.save()
    return redirect("dashboard:candidat_kyc")


################## Admin ############################

@login_required
@require_POST
def valider_kyc(request, dossier_id):
    """Valider kyc."""
    if request.user.role != User.ROLE_ADMIN:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect("dashboard:admin_kyc")

    dossier = get_object_or_404(DossierKYC, id=dossier_id)

    try:
        with transaction.atomic():
            dossier.valider(request.user)
            email_context = {
                "nom": dossier.candidat.user.get_username(),
            }
            transaction.on_commit(lambda: valider_kyc_mail(dossier.candidat.user.email, email_context))
    except Exception as e:
        messages.error(request, f"Erreur lors de la validation du dossier KYC ({dossier}): {e}")
        return redirect("dashboard:admin_kyc")
    dossier.valider(request.user)
    messages.success(request, f"Dossier KYC de {dossier.candidat} validé.")
    return redirect("dashboard:admin_kyc")


@login_required
@require_POST
def refuser_kyc(request, dossier_id):
    """Refuser kyc."""
    if request.user.role != User.ROLE_ADMIN:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect("dashboard:admin_kyc")

    dossier = get_object_or_404(DossierKYC, id=dossier_id)
    motif = request.POST.get("motif_refus", "")
    try:
        with transaction.atomic():
            dossier.refuser(request.user, motif=motif)
            email_context = {
                "nom": dossier.candidat.user.get_username(),
                "motif": motif
            }
            transaction.on_commit(lambda: refuser_kyc_mail(dossier.candidat.user.email, email_context))
    except Exception as e:
        messages.error(request, f"Erreur lors du refus du dossier KYC ({dossier}): {e}")
        return redirect("dashboard:admin_kyc")
    messages.success(request, f"Dossier KYC de {dossier.candidat} refusé.")
    return redirect("dashboard:admin_kyc")

