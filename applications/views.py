"""Module applications/views.py."""

import logging
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.db import transaction
from accounts.models import User, ProfilCandidat
from jobs.models import JobOffer
from .models import Candidature
from utils.matching import get_score

logger = logging.getLogger(__name__)
from preselection.services import evaluer_candidature
from notifications.views import postuler_mail


################## Candidat ############################

@login_required
def postuler(request, offre_id):
    """Le candidat postule à une offre publiée. Idempotent : une deuxième
    tentative sur la même offre redirige simplement vers la candidature existante."""
    if request.user.role != User.ROLE_CANDIDAT:
        messages.error(request, "Seuls les candidats peuvent postuler à une offre.")
        return redirect("dashboard:candidat_offres")

    offre = get_object_or_404(JobOffer, id=offre_id, status="PUBLIE")
    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)

    if offre.kyc_required and not profil.kyc_valide:
        messages.error(request, "Cette offre exige une vérification d'identité (KYC) validée avant de postuler.")
        return redirect("dashboard:candidat_offres")

    if Candidature.objects.filter(offre=offre, candidat=profil).exists():
        messages.info(request, "Vous avez déjà postulé à cette offre.")
        return redirect("dashboard:candidat_candidatures")

    score = None
    try:
        score = get_score(profil.embedding, offre.embedding)
    except Exception as e:
        logger.error(f"Erreur de calcul du score pour la candidature ({profil} -> {offre}): {e}")

    try:

        with transaction.atomic():

            candidature = Candidature.objects.create(
                offre=offre,
                candidat=profil,
                score_ia=score,
            )
            email_context = {
                "nom": request.user.get_username(),
                "offre": offre,
            }
            transaction.on_commit(lambda: postuler_mail(request.user.email, email_context))


    except IntegrityError:
        messages.info(request, "Vous avez déjà postulé à cette offre.")
        return redirect("dashboard:candidat_candidatures")

    if offre.selection_mode == "IA":
        try:
            evaluer_candidature(candidature)
            messages.success(request, f"Candidature évaluée et transmise automatiquement pour l'offre « {offre.title} ».")
            return redirect("dashboard:candidat_candidatures")
        except Exception as e:
            messages.error(request, f"Erreur lors de l'évaluation de la candidature ({candidature}): {e}")

    messages.success(request, f"Candidature envoyée pour l'offre « {offre.title} ».")
    return redirect("dashboard:candidat_candidatures")


@login_required
def retirer_candidature(request, candidature_id):
    """Le candidat retire sa candidature tant qu'elle n'a pas été traitée."""
    profil = get_object_or_404(ProfilCandidat, user=request.user)
    candidature = get_object_or_404(Candidature, id=candidature_id, candidat=profil)

    if candidature.statut in (Candidature.STATUT_ACCEPTE, Candidature.STATUT_REFUSE):
        messages.error(request, "Cette candidature ne peut plus être retirée.")
        return redirect("dashboard:candidat_candidatures")
    else:
        candidature.delete()
        messages.success(request, "Candidature retirée.")

    return redirect("dashboard:candidat_candidatures")


################## Recruteur ############################

@login_required
def accepter(request, offre_id, candidature_id):
    """Le recruiteur accepte la candidature en modifiant le satue sur accepter"""
    if request.user.role != User.ROLE_RECRUTEUR:
            messages.error(request, "Accès réservé aux recruteurs.")
            return redirect("dashboard:recruteur_candidatures")

    candidature = get_object_or_404(Candidature, id=candidature_id, 
    offre__recruiter=request.user)

    try:
        with transaction.atomic():

            candidature.accepter()
            email_context = {
                "nom": request.user.get_username(),
                "offre": candidature.offre,
            }
            transaction.on_commit(lambda: postuler_mail(request.user.email, email_context))

    except Exception as e:
        messages.error(request, f"Erreur lors de l'acceptation de la candidature ({candidature}): {e}")
        return redirect("dashboard:recruteur_candidatures_offre", offre_id=offre_id)
        
    return redirect("dashboard:recruteur_candidatures_offre", offre_id=offre_id)

@login_required
def refuser(request, offre_id, candidature_id):
    """Le recruiteur refuse la candidature em modifiant le status sur refuser tout en presisant ou pas le motif"""
    if request.user.role != User.ROLE_RECRUTEUR:
        messages.error(request, "Accès réservé aux recruteurs.")
        return redirect("dashboard:recruteur_candidatures")
    
    candidature = get_object_or_404(Candidature, id=candidature_id)
    motif = request.POST.get("motif_refus", "")

    try:
        with transaction.atomic():

            candidature.refuser(motif=request.POST.get("motif_refus", ""))
            email_context = {
                "nom": request.user.get_username(),
                "offre": candidature.offre,
                "candidature": candidature,
                "motif_refus": motif,
            }
            transaction.on_commit(lambda: postuler_mail(request.user.email, email_context))

    except Exception as e:
        messages.error(request, f"Erreur lors du refus de la candidature ({candidature}): {e}")
        return redirect("dashboard:recruteur_candidatures_offre", offre_id=offre_id)
    
    return redirect("dashboard:recruteur_candidatures_offre", offre_id=offre_id)

@login_required
def preselectionner(request, offre_id, candidature_id):
    """Le recruiteur préselectionne la candidature en modifiant le status sur préselectionné"""
    if request.user.role != User.ROLE_RECRUTEUR:
        messages.error(request, "Accès réservé aux recruteurs.")
        return redirect("dashboard:recruteur_candidatures")

    candidature = get_object_or_404(Candidature, id=candidature_id)

    try:
        with transaction.atomic():

            candidature.preselectionner()
            email_context = {
                "nom": request.user.get_username(),
                "offre": candidature.offre,
            }
            transaction.on_commit(lambda: postuler_mail(request.user.email, email_context))
    
    except Exception as e:
        messages.error(request, f"Erreur lors de la préselection de la candidature ({candidature}): {e}")
        return redirect("dashboard:recruteur_candidatures_offre", offre_id=offre_id)
        
    return redirect("dashboard:recruteur_candidatures_offre", offre_id=offre_id)

@login_required
def mettre_en_revision(request, offre_id, candidature_id):
    """Le recruteur met la candidature en révision en modifiant le statut sur EN_REVISION"""
    if request.user.role != User.ROLE_RECRUTEUR:
        messages.error(request, "Accès réservé aux recruteurs.")
        return redirect("dashboard:recruteur_candidatures")
    
    candidature = get_object_or_404(Candidature, id=candidature_id)

    try:
        with transaction.atomic():

            candidature.mettre_en_revision()
            email_context = {
                "nom": request.user.get_username(),
                "offre": candidature.offre,
            }
            transaction.on_commit(lambda: postuler_mail(request.user.email, email_context))

    except Exception as e:
        messages.error(request, f"Erreur lors de la mise en révision de la candidature ({candidature}): {e}")
        return redirect("dashboard:recruteur_candidatures_offre", offre_id=offre_id)

    return redirect("dashboard:recruteur_candidatures_offre", offre_id=offre_id)