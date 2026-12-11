"""Module jobs/views.py."""

from django.shortcuts import render
from datetime import date
import logging
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import JobOffer
from accounts.models import User, ProfilRecruteur, ProfilCandidat
from utils.cv_processor import vectorize_job_title_and_skills
logger = logging.getLogger(__name__)
################## Recruteur ############################

@login_required
def creer_offre(request):
    """Creer offre."""
    profil_recruteur, _ = ProfilRecruteur.objects.get_or_create(user=request.user)

    if not profil_recruteur.profile_completed:
        messages.error(request, "Complétez votre profil recruteur pour publier une offre.")
        return redirect("dashboard:recruteur_offres")

    if request.method == "POST":
        titre = request.POST.get('title')
        description = request.POST.get('description')
        # Compétences saisies séparées par des virgules -> liste propre pour le JSONField.
        competences_brut = request.POST.get('required_skills', '')
        competences = [c.strip() for c in competences_brut.split(',') if c.strip()]
        experience = request.POST.get('experience_level')
        contrat = request.POST.get('contract_type')
        salaire = request.POST.get('salary')
        lieu = request.POST.get('location')
        mode_selection = request.POST.get('selection_mode')
        score_min = request.POST.get('preselection_score')

        choix_statut = request.POST.get('statut')
        statut = choix_statut if choix_statut == 'PUBLIER' else 'BOUILLON'

        # Sécurisation du booléen pour la checkbox HTML (True si coché, False sinon)
        kyc_demander = request.POST.get('kyc_required') == 'True'

        delai_raw = request.POST.get('application_deadline')
        delai = date.fromisoformat(delai_raw) if delai_raw else None

        # Création de l'offre en base de données
        offre = JobOffer.objects.create(
            recruiter=request.user,  # Lie l'offre au recruteur connecté
            title=titre,
            description=description,
            required_skills=competences,
            experience_level=experience,
            contract_type=contrat,
            salary=salaire,
            location=lieu,
            application_deadline=delai,
            selection_mode=mode_selection,
            preselection_score=score_min,
            status=statut,
            kyc_required=kyc_demander
        )
        messages.success(request, "Offre créée avec succès !")
        return redirect("dashboard:recruteur_offres")

    return render(request, 'recruteur/offres_dash.html')


@login_required
def modifier_offre(request, offre_id):
    """Affiche puis enregistre les modifications d'une offre du recruteur.

    Le recruteur ouvre l'offre depuis un clic sur "Voir les détails" depuis le
    dashboard des offres. Le formulaire de détail est rendu avec les champs déjà
    remplis et les modifications sont publiées sur l'objet ``JobOffer``.
    """
    profil_recruteur, _ = ProfilRecruteur.objects.get_or_create(user=request.user)

    if not profil_recruteur.profile_completed:
        messages.error(request, "Complétez votre profil recruteur pour modifier une offre.")
        return redirect("dashboard:recruteur_offres")

    offre = get_object_or_404(JobOffer, id=offre_id, recruiter=request.user)

    if request.method == "POST":
        titre = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        competences_brut = request.POST.get('required_skills', '')
        competences = [c.strip() for c in competences_brut.split(',') if c.strip()]
        experience = request.POST.get('experience_level')
        contrat = request.POST.get('contract_type')
        salaire = request.POST.get('salary', '').strip()
        lieu = request.POST.get('location', '').strip()
        mode_selection = request.POST.get('selection_mode')
        score_min = request.POST.get('preselection_score')
        statut = request.POST.get('status') or offre.status
        kyc_demander = request.POST.get('kyc_required') == 'True'

        delai_raw = request.POST.get('application_deadline')
        delai = date.fromisoformat(delai_raw) if delai_raw else None

        if not titre or not description or not contrat or not lieu or not delai or not experience:
            messages.error(request, "Les champs obligatoires doivent être renseignés.")
            return redirect('dashboard:recruteur_offres')

        offre.title = titre
        offre.description = description
        offre.required_skills = competences
        offre.experience_level = experience
        offre.contract_type = contrat
        offre.salary = salaire or None
        offre.location = lieu
        offre.application_deadline = delai
        offre.selection_mode = mode_selection or offre.selection_mode
        offre.preselection_score = int(score_min or 0)
        offre.status = statut
        offre.kyc_required = kyc_demander
        offre.save()

        messages.success(request, "Offre mise à jour avec succès !")
        return redirect("dashboard:recruteur_offres")

    return render(request, 'recruteur/offres_dash.html', {'offre_detail': offre})
