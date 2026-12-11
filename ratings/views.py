"""Module ratings/views.py."""

from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from applications.models import Candidature
from accounts.models import User
from .models import Notation


@login_required
def noter_candidat(request, candidature_id):
    """Noter candidat."""
    if request.user.role not in [User.ROLE_RECRUTEUR, User.ROLE_ADMIN]:
        messages.error(request, "Seuls les recruteurs peuvent noter un candidat.")
        return redirect('dashboard:home')

    candidature = get_object_or_404(Candidature, id=candidature_id)

    if request.method == 'POST':
        if hasattr(candidature, 'notation'):
            messages.error(request, "Ce candidat a déjà été noté.")
            return redirect('dashboard:recruteur_candidatures_offre', offre_id=candidature.offre.id)

        note = request.POST.get('note')
        commentaire = request.POST.get('commentaire', '').strip()

        if not note or not note.isdigit() or not (1 <= int(note) <= 5):
            messages.error(request, "Merci de choisir une note entre 1 et 5.")
            return redirect('dashboard:recruteur_candidatures_offre', offre_id=candidature.offre.id)

        Notation.objects.create(
            recruteur=request.user,
            candidature=candidature,
            note=int(note),
            commentaire=commentaire,
        )
        messages.success(request, "Évaluation enregistrée avec succès.")

    return redirect('dashboard:recruteur_candidatures_offre', offre_id=candidature.offre.id)