"""Module dashboard/views.py."""

from django.shortcuts import render
from accounts.models import User
from django.contrib import messages
from django.shortcuts import redirect, get_object_or_404
from accounts.models import ProfilCandidat
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.urls import reverse
from jobs.models import JobOffer
from utils.matching import offers_matched
from applications.models import Candidature
from kyc.models import DossierKYC
import csv
from django.http import HttpResponse
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q

from django.http import FileResponse, Http404
from datetime import datetime
from .models import RapportAdmin
from .reports import calculer_rapport, generer_pdf_rapport
from datetime import datetime, timedelta
from django.db.models import Count
from django.db.models.functions import TruncWeek
from django.utils import timezone
from .models import RapportAdmin
from .reports import calculer_rapport, generer_pdf_rapport


#========================= admin dashboard =========================
@login_required
def admin_home_dash(request):
    """Dashboard d'accueil de l'administration.

    Agrège les chiffres globaux du système et les activités récentes pour
    fournir une lecture simple au super-utilisateur.
    """
    # --- KPIs globaux (CDC 3.8) ---
    total_utilisateurs = User.objects.count()
    total_candidats = User.objects.filter(role=User.ROLE_CANDIDAT).count()
    total_recruteurs = User.objects.filter(role=User.ROLE_RECRUTEUR).count()
    total_offres_publiees = JobOffer.objects.filter(status='PUBLIE').count()
    total_candidatures = Candidature.objects.count()
    kyc_en_attente = DossierKYC.objects.filter(statut=DossierKYC.STATUT_EN_ATTENTE).count()


    # --- Logs d'activité récents : fusion des derniers évènements de plusieurs modules ---
    activites = []
    for u in User.objects.order_by('-date_joined')[:5]:
        activites.append({
            'date': u.date_joined,
            'texte': f"Nouvel utilisateur inscrit : {u.email} ({u.get_role_display()})",
        })
    for c in Candidature.objects.select_related('offre', 'candidat').order_by('-date_candidature')[:5]:
        activites.append({
            'date': c.date_candidature,
            'texte': f"Nouvelle candidature : {c.candidat} → {c.offre.title}",
        })
    for d in DossierKYC.objects.select_related('candidat').order_by('-date_soumission')[:5]:
        activites.append({
            'date': d.date_soumission,
            'texte': f"Dossier KYC soumis par {d.candidat}",
        })
    activites_recentes = sorted(activites, key=lambda a: a['date'], reverse=True)[:8]
 
    context = {
        'user_role': request.user.role,
        'total_utilisateurs': total_utilisateurs,
        'total_candidats': total_candidats,
        'total_recruteurs': total_recruteurs,
        'total_offres_publiees': total_offres_publiees,
        'total_candidatures': total_candidatures,
        'kyc_en_attente': kyc_en_attente,
        'activites_recentes': activites_recentes,
    }
    return render(request, 'admin/dash_home.html', context)
 

@login_required
def admin_kyc_dash(request):
    """Affiche les dossiers KYC soumis pour supervision admin."""
    dossiers = DossierKYC.objects.order_by('-date_soumission')
    # statut = request.GET.get('statut', 'EN_ATTENTE')
    # if statut:
    #     dossiers = dossiers.filter(statut=statut)


    context = {
        'user_role': request.user.role,
        'dossiers': dossiers,
    }
    return render(request, 'admin/kyc_dash.html', context)

@login_required
def admin_profil_dash(request):
    """Construit le profil visible de l'administration.

    Cette vue sert le template statique d'identité de compte pour l'admin sans
    s'appuyer sur un formulaire de modification lourd.
    """
    context = {
        'user_role': request.user.role,
        'admin': request.user,
        'nom': request.user.last_name or '',
        'prenom': request.user.first_name or '',
        'email': request.user.email,
    }
    return render(request, 'admin/profil_dash.html', context)

@login_required
def admin_rapport_dash(request):
    """Point d'entrée simple pour générer ou lire un rapport admin."""
    if request.method == 'POST':
        type_rapport = request.POST.get('type_rapport') or 'GLOBAL'
        date_debut = request.POST.get('date_debut')
        date_fin = request.POST.get('date_fin')

        if not date_debut or not date_fin:
            messages.error(request, "Choisissez une période complète.")
            return redirect('dashboard:admin_rapport')

        try:
            date_debut = datetime.strptime(date_debut, '%Y-%m-%d').date()
            date_fin = datetime.strptime(date_fin, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            messages.error(request, "Dates invalides.")
            return redirect('dashboard:admin_rapport')

        nombre, details = calculer_rapport(type_rapport, date_debut, date_fin)
        pdf_file = generer_pdf_rapport(dict(RapportAdmin.TYPE_CHOICES)[type_rapport], date_debut, date_fin, nombre, details)

        rapport = RapportAdmin.objects.create(
            type_rapport=type_rapport,
            date_debut=date_debut,
            date_fin=date_fin,
            nombre=nombre,
            genere_par=request.user,
        )
        rapport.fichier_pdf.save(pdf_file.name, pdf_file)

        messages.success(request, "Rapport généré avec succès.")
        return redirect('dashboard:admin_rapport')

    context = {
        'user_role': request.user.role,
        'rapports': RapportAdmin.objects.all()[:10],
    }
    return render(request, 'admin/rapport_dash.html', context)





def est_admin(user):
    """Est admin."""
    return user.is_authenticated and user.role == User.ROLE_ADMIN


@login_required
@user_passes_test(est_admin)
def rapports_admin(request):
    """Historique des rapports générés et écran de génération admin."""
    if request.method == 'POST':
        type_rapport = request.POST.get('type_rapport') or 'GLOBAL'
        date_debut = datetime.strptime(request.POST.get('date_debut'), '%Y-%m-%d').date()
        date_fin = datetime.strptime(request.POST.get('date_fin'), '%Y-%m-%d').date()

        nombre, details = calculer_rapport(type_rapport, date_debut, date_fin)
        pdf_file = generer_pdf_rapport(dict(RapportAdmin.TYPE_CHOICES)[type_rapport], date_debut, date_fin, nombre, details)

        rapport = RapportAdmin.objects.create(
            type_rapport=type_rapport,
            date_debut=date_debut,
            date_fin=date_fin,
            nombre=nombre,
            genere_par=request.user,
        )
        rapport.fichier_pdf.save(pdf_file.name, pdf_file)

        messages.success(request, "Rapport généré avec succès.")
        return redirect('dashboard:rapports_admin')

    context = {
        'user_role': request.user.role,
        'rapports': RapportAdmin.objects.all()[:50],
    }
    return render(request, 'admin/rapports.html', context)


@login_required
@user_passes_test(est_admin)
def telecharger_rapport(request, rapport_id):
    """Télécharge un rapport PDF déjà persisté côté stockage."""
    rapport = get_object_or_404(RapportAdmin, id=rapport_id)
    if not rapport.fichier_pdf:
        raise Http404("Fichier introuvable.")
    return FileResponse(rapport.fichier_pdf.open('rb'), as_attachment=True, filename=f"rapport_{rapport.id}.pdf")


@login_required
@user_passes_test(est_admin)
def supprimer_rapport(request, rapport_id):
    """Supprime un rapport admin ainsi que son fichier PDF attaché."""
    rapport = get_object_or_404(RapportAdmin, id=rapport_id)
    if rapport.fichier_pdf:
        rapport.fichier_pdf.delete(save=False)
    rapport.delete()
    messages.success(request, "Rapport supprimé.")
    return redirect('dashboard:rapports_admin')







#========================= recruteur dashboard =========================
@login_required
def recruteur_home_dash(request):
    """Dashboard d'accueil du recruteur avec les KPI de publication."""
    offres = JobOffer.objects.filter(recruiter=request.user)
    candidatures = Candidature.objects.filter(offre__recruiter=request.user)

    context = {
        'user_role': request.user.role,
        'nombre_offres': offres.count(),
        'nombre_candidatures': candidatures.count(),
        'nombre_preselectionnes': candidatures.filter(statut=Candidature.STATUT_PRESELECTIONNE).count(),
        'offres_recentes': offres.order_by('-date_creation')[:3],
    }
    return render(request, 'recruteur/dash_home.html', context)

@login_required
def recruteur_candidatures_dash(request):
    """Retourne les candidatures filtrables du recruteur par offre/statut/score."""
    """
    On a ici la view qui retourne les candidatures pour chaque recruiteur,
    filtrables par offre, statut et score IA minimum via l'URL (GET).
    """
    role = request.user.role
    offres = JobOffer.objects.filter(recruiter=request.user)

    offre_id = request.GET.get('offre', '')
    statut = request.GET.get('statut', '')
    score_min = request.GET.get('score_min', '')
    msg = ''

    if offre_id:
        if not offres.filter(id=offre_id).exists():
            msg = f"Aucune offre trouvée pour l'offre recherchée."
        offres = offres.filter(id=offre_id)

    if statut:
        if not Candidature.objects.filter(offre__in=offres, statut=statut).exists():
            msg = f"Aucune candidature trouvée pour le statut '{statut}'."

    if score_min:
        try:
            score_min_int = int(score_min)
            if not Candidature.objects.filter(offre__in=offres, score_ia__gte=score_min_int).exists():
                msg = f"Aucune candidature trouvée pour un score IA minimum de {score_min}."
        except ValueError:
            msg = "Le score minimum doit être un nombre entier."

    candidatures_par_offre = []
    for offre in offres:
        candidatures = Candidature.objects.filter(offre=offre).select_related('candidat').order_by('-date_candidature')

        if statut:
            candidatures = candidatures.filter(statut=statut)
        if score_min:
            candidatures = candidatures.filter(score_ia__gte=int(score_min))

        # si un filtre spécifique aux candidatures est actif et qu'il n'y a
        # plus rien à montrer pour cette offre, on ne l'affiche pas
        if (statut or score_min) and not candidatures.exists():
            continue

        candidatures_par_offre.append((offre, candidatures))

    context = {
        'user_role': role,
        'candidatures_par_offre': candidatures_par_offre,
        'toutes_les_offres': JobOffer.objects.filter(recruiter=request.user),
        'filtre_offre': offre_id,
        'filtre_statut': statut,
        'filtre_score_min': score_min,
        'msg': msg,
    }
    return render(request, 'recruteur/candidatures_dash.html', context)

@login_required
def recruteur_candidatures(request, offre_id):
    """
    On a ici la view qui retourne les candidatures pour une offre spécifique
    """
    role = request.user.role
    offre = get_object_or_404(JobOffer, id=offre_id, recruiter=request.user)
    candidatures = Candidature.objects.filter(offre=offre).select_related('candidat').order_by('-date_candidature')

    context = {
        'user_role': role,
        'offre': offre,
        'candidatures': candidatures,
    }
    return render(request, 'recruteur/candidatures.html', context)

@login_required
def recruteur_offres_dash(request):
    '''
    On a ici la view qui retourne les offres créées par chaque recruteur,
    filtrables par statut, type de contrat et localisation via l'URL (GET).
    '''
    msg = ''
    offres = JobOffer.objects.filter(recruiter=request.user).order_by('-date_creation')

    if not offres.exists():
        msg = "Vous n'avez pas encore publié d'offres."

    statut = request.GET.get('statut', '')
    contrat = request.GET.get('contrat', '')
    localisation = request.GET.get('localisation', '').strip()

    if statut:
        offres = offres.filter(status=statut)
        if not offres.exists():
            msg = f"Aucune offre trouvée pour le statut '{statut}'."

    if contrat:
        offres = offres.filter(contract_type=contrat)
        if not offres.exists():
            msg = f"Aucune offre trouvée pour le type de contrat '{contrat}'."
    if localisation:
        if not offres.filter(location__icontains=localisation).exists():
            msg = f"Aucune offre trouvée pour la localisation '{localisation}'."
        offres = offres.filter(location__icontains=localisation)

    context = {
        'user_role': request.user.role,
        'offres': offres,
        'msg': msg,
        'filtre_statut': statut,
        'filtre_contrat': contrat,
        'filtre_localisation': localisation,
    }
    return render(request, 'recruteur/offres_dash.html', context)

from django.contrib.auth import update_session_auth_hash
from accounts.models import ProfilRecruteur


@login_required
def recruteur_profil_dash(request):
    """Profil de la structure recruteur : informations légales, contact et logo."""
    profil, _ = ProfilRecruteur.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        if request.POST.get('form_type') == 'mot_de_passe':
            ancien = request.POST.get('ancien_mot_de_passe', '')
            nouveau = request.POST.get('nouveau_mot_de_passe', '')
            confirmation = request.POST.get('confirmation_mot_de_passe', '')

            if not request.user.check_password(ancien):
                messages.error(request, "Mot de passe actuel incorrect.")
            elif nouveau != confirmation:
                messages.error(request, "Les deux mots de passe ne correspondent pas.")
            elif len(nouveau) < 8:
                messages.error(request, "Le nouveau mot de passe doit contenir au moins 8 caractères.")
            else:
                request.user.set_password(nouveau)
                request.user.save()
                update_session_auth_hash(request, request.user)  # évite d'être déconnecté
                messages.success(request, "Mot de passe modifié avec succès.")
            return redirect('dashboard:recruteur_profil')

        else:
            profil.raison_sociale = request.POST.get('raison_sociale', '').strip()
            profil.nom_commercial = request.POST.get('nom_commercial', '').strip()
            profil.description = request.POST.get('description', '').strip()
            profil.secteur = request.POST.get('secteur', '')
            profil.site_web = request.POST.get('site_web', '').strip()
            profil.linkedin = request.POST.get('linkedin', '').strip()
            profil.numero_immatriculation = request.POST.get('numero_immatriculation', '').strip()
            profil.numero_fiscal = request.POST.get('numero_fiscal', '').strip()
            profil.forme_juridique = request.POST.get('forme_juridique', '')
            profil.capital_social = request.POST.get('capital_social', '').strip()
            profil.adresse_siege = request.POST.get('adresse_siege', '').strip()
            profil.telephone_contact = request.POST.get('telephone_contact', '').strip()
            profil.email_contact = request.POST.get('email_contact', '').strip()

            if request.FILES.get('logo'):
                profil.logo = request.FILES['logo']

            profil.save()
            messages.success(request, "Informations de l'entreprise mises à jour.")
            return redirect('dashboard:recruteur_profil')

    context = {
        'user_role': request.user.role,
        'profil': profil,
    }
    return render(request, 'recruteur/profil_dash.html', context)

@login_required
def exporter_offres_csv(request):
    """Exporter offres csv."""
    offres = JobOffer.objects.filter(recruiter=request.user).order_by('-date_creation')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="mes_offres.csv"'

    writer = csv.writer(response)
    writer.writerow(['Titre', 'Localisation', 'Contrat', 'Statut', 'Date limite', 'Candidatures', 'Date de création'])

    for offre in offres:
        writer.writerow([
            offre.title,
            offre.location,
            offre.get_contract_type_display(),
            offre.get_status_display(),
            offre.application_deadline,
            offre.candidatures.count(),
            offre.date_creation.strftime('%d/%m/%Y'),
        ])

    return response


@login_required
def exporter_offres_pdf(request):
    """Exporter offres pdf."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm

    offres = JobOffer.objects.filter(recruiter=request.user).order_by('-date_creation')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="mes_offres.pdf"'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4), topMargin=1.5 * cm)
    styles = getSampleStyleSheet()

    elements = [Paragraph(f"Offres publiées par {request.user.get_full_name() or request.user.email}", styles['Title'])]

    data = [['Titre', 'Localisation', 'Contrat', 'Statut', 'Date limite', 'Candidatures']]
    for offre in offres:
        data.append([
            offre.title,
            offre.location,
            offre.get_contract_type_display(),
            offre.get_status_display(),
            offre.application_deadline.strftime('%d/%m/%Y'),
            str(offre.candidatures.count()),
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A5F')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3F4F6')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))

    elements.append(table)
    doc.build(elements)
    return response

@login_required
def exporter_candidatures_csv(request, offre_id):
    """Exporte les candidatures d'une offre donnée au format CSV."""
    offre = get_object_or_404(JobOffer, id=offre_id, recruiter=request.user)
    candidatures = Candidature.objects.filter(offre=offre).select_related('candidat__user').order_by('-date_candidature')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="candidatures_{offre.title}.csv"'

    writer = csv.writer(response)
    writer.writerow(['Candidat', 'Email', 'Date de candidature', 'Score IA', 'Statut'])

    for c in candidatures:
        writer.writerow([
            c.candidat.user.get_full_name() or c.candidat.user.username,
            c.candidat.user.email,
            c.date_candidature.strftime('%d/%m/%Y'),
            c.score_ia if c.score_ia is not None else '',
            c.get_statut_display(),
        ])

    return response


@login_required
def exporter_candidatures_pdf(request, offre_id):
    """Exporter candidatures pdf."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm

    offre = get_object_or_404(JobOffer, id=offre_id, recruiter=request.user)
    candidatures = Candidature.objects.filter(offre=offre).select_related('candidat__user').order_by('-date_candidature')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="candidatures_{offre.title}.pdf"'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4), topMargin=1.5 * cm)
    styles = getSampleStyleSheet()

    elements = [Paragraph(f"Candidatures — {offre.title}", styles['Title'])]

    data = [['Candidat', 'Email', 'Date', 'Score IA', 'Statut']]
    for c in candidatures:
        data.append([
            c.candidat.user.get_full_name() or c.candidat.user.username,
            c.candidat.user.email,
            c.date_candidature.strftime('%d/%m/%Y'),
            f"{c.score_ia}%" if c.score_ia is not None else '—',
            c.get_statut_display(),
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A5F')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3F4F6')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))

    elements.append(table)
    doc.build(elements)
    return response


# ========================= Dashboard Candidat =========================


@login_required
def candidat_profil_dash(request):
    """Affiche et met à jour le profil complet du candidat connecté.

    Cette vue collecte les données publiques et de parcours du candidat
    (identité, bio, localisation, contact, niveau d'expérience, CV, photo,
    compétences, langues, expériences professionnelles et formations) et
    sauvegarde les évolutions envoyées par le formulaire HTML.
    """
    from django.contrib import messages
    from django.shortcuts import redirect
    from accounts.models import ProfilCandidat
    from ai.tasks import process_cv_task
    import json as _json

    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)

    if request.method == 'POST':

        # ---------- Compétences ----------
        if 'nouvelle_competence' in request.POST:
            comp = request.POST.get('nouvelle_competence', '').strip()
            if comp:
                profil.competences = profil.competences + [comp]
                profil.save()
                messages.success(request, "Compétence ajoutée.")
            return redirect('dashboard:candidat_profil')

        if 'competence_supprimer_index' in request.POST:
            idx = int(request.POST.get('competence_supprimer_index'))
            comps = profil.competences
            if 0 <= idx < len(comps):
                comps.pop(idx)
                profil.competences = comps
                profil.save()
                messages.success(request, "Compétence supprimée.")
            return redirect('dashboard:candidat_profil')

        if 'competence_modifiee' in request.POST:
            idx = int(request.POST.get('competence_index', -1))
            comps = profil.competences
            if 0 <= idx < len(comps):
                comps[idx] = request.POST.get('competence_modifiee', '').strip()
                profil.competences = comps
                profil.save()
                messages.success(request, "Compétence mise à jour.")
            return redirect('dashboard:candidat_profil')

        # ---------- Langues ----------
        if 'nouvelle_langue_nom' in request.POST:
            nom = request.POST.get('nouvelle_langue_nom', '').strip()
            if nom:
                profil.langues = profil.langues + [{
                    'nom': nom,
                    'niveau': request.POST.get('nouvelle_langue_niveau', ''),
                }]
                profil.save()
                messages.success(request, "Langue ajoutée.")
            return redirect('dashboard:candidat_profil')

        if 'langue_supprimer_index' in request.POST:
            idx = int(request.POST.get('langue_supprimer_index'))
            langues = profil.langues
            if 0 <= idx < len(langues):
                langues.pop(idx)
                profil.langues = langues
                profil.save()
                messages.success(request, "Langue supprimée.")
            return redirect('dashboard:candidat_profil')

        if 'langue_modifiee_nom' in request.POST:
            idx = int(request.POST.get('langue_index', -1))
            langues = profil.langues
            if 0 <= idx < len(langues):
                langues[idx] = {
                    'nom': request.POST.get('langue_modifiee_nom', '').strip(),
                    'niveau': request.POST.get('langue_modifiee_niveau', ''),
                }
                profil.langues = langues
                profil.save()
                messages.success(request, "Langue mise à jour.")
            return redirect('dashboard:candidat_profil')

        # ---------- Expériences ----------
        if 'experience_supprimer_index' in request.POST:
            idx = int(request.POST.get('experience_supprimer_index'))
            exps = profil.experiences
            if 0 <= idx < len(exps):
                exps.pop(idx)
                profil.experiences = exps
                profil.save()
                messages.success(request, "Expérience supprimée.")
            return redirect('dashboard:candidat_profil')

        if 'experience_poste' in request.POST:
            data = {
                'poste': request.POST.get('experience_poste', '').strip(),
                'entreprise': request.POST.get('experience_entreprise', '').strip(),
                'debut': request.POST.get('experience_debut', '').strip(),
                'fin': request.POST.get('experience_fin', '').strip(),
                'description': request.POST.get('experience_description', '').strip(),
            }
            if not data['poste'] or not data['entreprise']:
                messages.error(request, "Le poste et l'entreprise sont obligatoires.")
                return redirect('dashboard:candidat_profil')
            idx_raw = request.POST.get('experience_index')
            exps = profil.experiences
            if idx_raw is not None and 0 <= int(idx_raw) < len(exps):
                exps[int(idx_raw)] = data
                messages.success(request, "Expérience mise à jour.")
            else:
                exps.append(data)
                messages.success(request, "Expérience ajoutée.")
            profil.experiences = exps
            profil.save()
            return redirect('dashboard:candidat_profil')

        # ---------- Formations ----------
        if 'formation_supprimer_index' in request.POST:
            idx = int(request.POST.get('formation_supprimer_index'))
            forms_ = profil.formations
            if 0 <= idx < len(forms_):
                forms_.pop(idx)
                profil.formations = forms_
                profil.save()
                messages.success(request, "Formation supprimée.")
            return redirect('dashboard:candidat_profil')

        if 'formation_poste' in request.POST:
            data = {
                'poste': request.POST.get('formation_poste', '').strip(),
                'etablissement': request.POST.get('formation_etablissement', '').strip(),
                'debut': request.POST.get('formation_debut', '').strip(),
                'fin': request.POST.get('formation_fin', '').strip(),
                'description': request.POST.get('formation_description', '').strip(),
            }
            if not data['poste'] or not data['etablissement']:
                messages.error(request, "Le diplôme et l'établissement sont obligatoires.")
                return redirect('dashboard:candidat_profil')
            idx_raw = request.POST.get('formation_index')
            forms_ = profil.formations
            if idx_raw is not None and 0 <= int(idx_raw) < len(forms_):
                forms_[int(idx_raw)] = data
                messages.success(request, "Formation mise à jour.")
            else:
                forms_.append(data)
                messages.success(request, "Formation ajoutée.")
            profil.formations = forms_
            profil.save()
            return redirect('dashboard:candidat_profil')

        # ---------- Formulaire principal (identité, coordonnées, bio, photo, CV) ----------
        profil.nom = request.POST.get('nom', profil.nom)
        profil.prenom = request.POST.get('prenom', profil.prenom)
        profil.localisation = request.POST.get('localisation', profil.localisation)
        profil.telephone = request.POST.get('telephone', profil.telephone)
        profil.bio = request.POST.get('bio', profil.bio)
        profil.niveau_experience = request.POST.get('niveau_experience', profil.niveau_experience)
        if request.FILES.get('photo'):
            profil.photo = request.FILES['photo']
        elif request.POST.get('photo_supprimee') == '1':
            if profil.photo:
                profil.photo.delete(save=False)
            profil.photo = None

        nouveau_cv = request.FILES.get('cv')
        if nouveau_cv:
            if profil.cv:
                profil.cv.delete(save=False)
            profil.cv = nouveau_cv
            profil.cv_processing = True
            profil.cv_error = None

        profil.save()

        if nouveau_cv:
            async_result = process_cv_task.delay(request.user.id, profil.cv.name)
            profil.cv_processing_task_id = async_result.id
            profil.save()
            messages.info(request, "CV envoyé, analyse en cours...")
        else:
            messages.success(request, "Profil mis à jour avec succès.")

        return redirect('dashboard:candidat_profil')

    context = {
        'user_role': request.user.role,
        'profil_candidat': profil,
        'profil_completion': profil.completion_score,
        'cv_filename': profil.cv.name.rsplit('/', 1)[-1] if profil.cv else '',
    }
    return render(request, 'candidat/profil_dash.html', context)
# ========================= Gestion des Expériences =========================
@login_required
def modifier_experience(request, index):
    """Met à jour une expérience du candidat dans son profil JSON.

    L'index de l'expérience est fourni dans l'URL ; en mode POST les
    nouvelles valeurs sont validées puis écrites dans le tableau
    ``profil.experiences``.
    """
    profil = get_object_or_404(ProfilCandidat, user=request.user)

    if request.method == 'POST':
        poste = request.POST.get('poste', '').strip()
        entreprise = request.POST.get('entreprise', '').strip()
        debut = request.POST.get('debut', '').strip()
        fin = request.POST.get('fin', '').strip()
        description = request.POST.get('description', '').strip()

        if not poste or not entreprise:
            messages.error(request, "Le poste et l'entreprise sont obligatoires.")
            return redirect('dashboard:candidat_profil')

        if 0 <= index < len(profil.experiences):
            profil.experiences[index] = {
                'poste': poste,
                'entreprise': entreprise,
                'debut': debut,
                'fin': fin,
                'description': description,
            }
            profil.save()
            messages.success(request, "Expérience mise à jour avec succès.")
        else:
            messages.error(request, "Expérience introuvable.")

        return redirect('dashboard:candidat_profil')

    # Si GET, on affiche le formulaire de modification
    experience = profil.experiences[index] if 0 <= index < len(profil.experiences) else None
    if not experience:
        messages.error(request, "Expérience introuvable.")
        return redirect('dashboard:candidat_profil')

    return render(request, 'candidat/profil_dash.html', {'experience': experience, 'index': index})

@login_required
def supprimer_experience(request, index):
    """Supprime une expérience du candidat depuis son profil.

    La suppression est sécurisée par l'index fourni en URL et ne peut
    toucher qu'une expérience appartenant au profil connecté.
    """
    profil = get_object_or_404(ProfilCandidat, user=request.user)

    if request.method == 'POST':
        if 0 <= index < len(profil.experiences):
            profil.experiences.pop(index)
            profil.save()
            messages.success(request, "Expérience supprimée avec succès.")
        else:
            messages.error(request, "Expérience introuvable.")
        return redirect('dashboard:candidat_profil')

    # Si GET, on affiche la confirmation de suppression
    experience = profil.experiences[index] if 0 <= index < len(profil.experiences) else None
    if not experience:
        messages.error(request, "Expérience introuvable.")
        return redirect('dashboard:candidat_profil')

    return render(request, 'candidat/profil_dash.html', {'experience': experience, 'index': index})

# ========================= Gestion des Formations =========================
@login_required
def modifier_formation(request, index):
    """Met à jour une formation du candidat dans son parcours scolaire.

    Cette vue travaille sur le tableau JSON ``profil.formations`` et accepte
    l'envoi d'un formulaire de modification ou de création au niveau UI.
    """
    profil = get_object_or_404(ProfilCandidat, user=request.user)

    if request.method == 'POST':
        poste = request.POST.get('poste', '').strip()
        etablissement = request.POST.get('etablissement', '').strip()
        debut = request.POST.get('debut', '').strip()
        fin = request.POST.get('fin', '').strip()
        description = request.POST.get('description', '').strip()

        if not poste or not etablissement:
            messages.error(request, "Le diplôme et l'établissement sont obligatoires.")
            return redirect('dashboard:candidat_profil')

        if 0 <= index < len(profil.formations):
            profil.formations[index] = {
                'poste': poste,
                'etablissement': etablissement,
                'debut': debut,
                'fin': fin,
                'description': description,
            }
            profil.save()
            messages.success(request, "Formation mise à jour avec succès.")
        else:
            messages.error(request, "Formation introuvable.")

        return redirect('dashboard:candidat_profil')

    # Si GET, on affiche le formulaire de modification
    formation = profil.formations[index] if 0 <= index < len(profil.formations) else None
    if not formation:
        messages.error(request, "Formation introuvable.")
        return redirect('dashboard:candidat_profil')

    return render(request, 'candidat/profil_dash.html', {'formation': formation, 'index': index})

@login_required
def supprimer_formation(request, index):
    """Supprime une formation renseignée par le candidat.

    L'opération est fondée sur l'index de la formation à retirer dans le
    tableau JSON du profil.
    """
    profil = get_object_or_404(ProfilCandidat, user=request.user)

    if request.method == 'POST':
        if 0 <= index < len(profil.formations):
            profil.formations.pop(index)
            profil.save()
            messages.success(request, "Formation supprimée avec succès.")
        else:
            messages.error(request, "Formation introuvable.")
        return redirect('dashboard:candidat_profil')

    # Si GET, on affiche la confirmation de suppression
    formation = profil.formations[index] if 0 <= index < len(profil.formations) else None
    if not formation:
        messages.error(request, "Formation introuvable.")
        return redirect('dashboard:candidat_profil')

    return render(request, 'candidat/profil_dash.html', {'formation': formation, 'index': index})

# ========================= Gestion du CV =========================
@login_required
def cv_status(request):
    """Retourne l'état actuel de traitement du CV du candidat.

    Le client utilise cette API légère pour savoir si un CV est bien chargé,
    s'il est en cours d'analyse et si une erreur a été remontée.
    """
    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)
    return JsonResponse({
        'cv_processing': profil.cv_processing,
        'cv_error': profil.cv_error,
        'a_un_cv': bool(profil.cv),
    })


@login_required
@require_POST
def supprimer_cv(request):
    """Supprimer cv."""
    if request.user.role != User.ROLE_CANDIDAT:
        return JsonResponse({'erreur': 'Accès refusé.'}, status=403)

    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)
    if profil.cv:
        profil.cv.delete(save=False)
    profil.cv = None
    profil.cv_processing = False
    profil.cv_processing_task_id = None
    profil.cv_error = None
    profil.save()

    return JsonResponse({'ok': True})

# ========================= Dashboard Candidat =========================
@login_required
def candidat_home_dash(request):
    """Construit le tableau de bord d'accueil du candidat connecté.

    La vue agrège les stats liées à ses candidatures et calcule un score
    d'acceptation. Elle enrichit aussi le contexte avec des offres
    recommandées selon le profil vectorisé du candidat.
    """
    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)

    candidatures = Candidature.objects.filter(candidat=profil)
    candidatures_en_cours = candidatures.exclude(
        statut__in=[Candidature.STATUT_ACCEPTE, Candidature.STATUT_REFUSE]
    ).count()
    candidatures_acceptees = candidatures.filter(statut=Candidature.STATUT_ACCEPTE).count()

    total_candidatures = candidatures.count()
    taux_acceptation = round((candidatures_acceptees / total_candidatures) * 100) if total_candidatures else 0

    offres = JobOffer.objects.filter(status="PUBLIE").order_by('-date_creation')
    offres = offers_matched(request, profil, offres)
    offres = offres[:3]

    context = {
        "user_role": request.user.role,
        'profil_completion': profil.completion_score,
        'candidatures_en_cours': candidatures_en_cours,
        'candidatures_acceptees': candidatures_acceptees,
        'taux_acceptation': taux_acceptation,
        "offres_recommandees": offres,
    }
    return render(request, 'candidat/dash_home.html', context)


@login_required
def candidat_offres_dash(request):
    """
    Liste des offres publiées. Si le profil du candidat est déjà vectorisé,
    on ne garde que les offres qui matchent (score >= MATCHING_THRESHOLD).
    Les filtres de recherche sont envoyés par GET et appliqués ici.
    """
    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)

    offres_postulees_ids = profil.candidatures.values_list('offre_id', flat=True)

    offres = (
        JobOffer.objects
        .filter(status="PUBLIE")
        .exclude(id__in=offres_postulees_ids)
        .order_by('-date_creation')
    )

    offres = offers_matched(request, profil, offres)

    mot_cle = (request.GET.get('mot_cle') or '').strip()
    localisation = (request.GET.get('localisation') or '').strip()
    type_contrat = (request.GET.get('type_contrat') or '').strip()
    msg = ''

    if mot_cle:
        mot_cle_low = mot_cle.lower()
        offres = [
            offre for offre in offres
            if mot_cle_low in (getattr(offre, 'title', '') or '').lower()
            or mot_cle_low in (getattr(offre, 'description', '') or '').lower()
        ]

        if not offres:
            msg = f"Aucune offre trouvée pour le mot-clé '{mot_cle}'."


    if localisation:
        localisation_low = localisation.lower()
        offres = [
            offre for offre in offres
            if localisation_low in (getattr(offre, 'location', '') or '').lower()
        ]
        if not offres:
            msg = f"Aucune offre trouvée pour la localisation '{localisation}'."

    if type_contrat:
        offres = [
            offre for offre in offres
            if getattr(offre, 'contract_type', '') == type_contrat
        ]
        if not offres:
            msg = f"Aucune offre trouvée pour le type de contrat '{type_contrat}'."
    
    paginator = Paginator(offres, 12)
    page_number = request.GET.get('page')

    try:
        page_obj = paginator.get_page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.get_page(1)
    except EmptyPage:
        page_obj = paginator.get_page(paginator.num_pages)

    page_range = list(page_obj.paginator.get_elided_page_range(page_obj.number))
    ellipsis = page_obj.paginator.ELLIPSIS

    page_params = request.GET.copy()
    page_params.pop('page', None)
    querystring = page_params.urlencode()

    context = {
        'user_role': request.user.role,
        'msg': msg,
        'offres': page_obj.object_list,
        'page_obj': page_obj,
        'page_range': page_range,
        'ellipsis': ellipsis,
        'querystring': querystring,
        'mot_cle': mot_cle,
        'localisation': localisation,
        'type_contrat': type_contrat,
        'profil_candidat': profil,
        'profil_completion': profil.completion_score,
    }
    return render(request, 'candidat/offres_dash.html', context)

@login_required
def candidat_kyc_dash(request):
    """Retourne le contexte d'affichage de la page KYC du candidat.

    Cette vue charge le dossier KYC associé au profil candidat ainsi que le
    score de complétion du profil pour l'affichage du dashboard.
    """
    profil, _ = ProfilCandidat.objects.get_or_create(user=request.user)
    dossier = getattr(profil, 'dossier_kyc', None)

    context = {
        'user_role': request.user.role,
        'profil_candidat': profil,
        'profil_completion': profil.completion_score,
        'dossier_kyc': dossier,
    }
    return render(request, 'candidat/kyc_dash.html', context)

@login_required
def candidat_candidatures_dash(request):
    """Affiche les candidatures du candidat avec filtres en GET.

    Le dashboard candidat lit les filtres ``statut`` et plage de date
    fournis dans l'URL et retourne les candidatures acquises au profil
    courant, groupées par statistiques globales.
    """
    role = request.user.role
    profil = get_object_or_404(ProfilCandidat, user=request.user)

    statut = (request.GET.get('statut') or '').strip()
    date_debut = (request.GET.get('date_debut') or '').strip()
    date_fin = (request.GET.get('date_fin') or '').strip()
    msg = ''

    candidatures = Candidature.objects.filter(candidat=profil).select_related('offre')

    if statut:
        candidatures = candidatures.filter(statut=statut)
        if not candidatures.exists():
            msg = f"Aucune candidature trouvée pour le statut '{statut}'."

    if date_debut:
        candidatures = candidatures.filter(date_candidature__date__gte=date_debut)
        if not candidatures.exists():
            msg = f"Aucune candidature trouvée après le {date_debut}."

    if date_fin:
        candidatures = candidatures.filter(date_candidature__date__lte=date_fin)
        if not candidatures.exists():
            msg = f"Aucune candidature trouvée avant le {date_fin}."

    candidatures = candidatures.order_by('-date_candidature')

    candidatures_total = candidatures.count()
    candidatures_en_attente = candidatures.filter(statut=Candidature.STATUT_EN_ATTENTE).count()
    candidatures_preselectionnees = candidatures.filter(statut=Candidature.STATUT_PRESELECTIONNE).count()
    candidatures_acceptees = candidatures.filter(statut=Candidature.STATUT_ACCEPTE).count()
    candidatures_refusees = candidatures.filter(statut=Candidature.STATUT_REFUSE).count()
    candidatures_revision = candidatures.filter(statut=Candidature.STATUT_EN_REVISION).count()
    context = {
        'user_role': role,
        'candidatures': candidatures,
        'candidatures_total': candidatures_total,
        'candidatures_en_attente': candidatures_en_attente,
        'candidatures_preselectionnees': candidatures_preselectionnees,
        'candidatures_acceptees': candidatures_acceptees,
        'candidatures_refusees': candidatures_refusees,
        'candidatures_revision': candidatures_revision,
        'msg': msg,
        'filtre_statut': statut,
        'filtre_date_debut': date_debut,
        'filtre_date_fin': date_fin,
    }
    return render(request, 'candidat/candidatures_dash.html', context)

