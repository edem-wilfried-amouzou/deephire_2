"""Module notifications/tasks.py."""

from celery import shared_task
from django.core.mail import EmailMessage
from django.utils import timezone
from datetime import timedelta
from jobs.models import JobOffer
from kyc.models import DossierKYC
from accounts.models import User
from .models import Notification

@shared_task
def envoyer_notification_email(user_id, titre, message):
    """Envoyer notification email."""
    try:
        user = User.objects.get(id=user_id)
        Notification.objects.create(destinataire=user, titre=titre, message=message)
        from django.core.mail import send_mail
        send_mail(titre, message, 'noreply@deephire.dev', [user.email], fail_silently=True)
    except User.DoesNotExist:
        pass

# --- TÂCHES PLANIFIÉES (MODULE 10) ---

@shared_task
def archiver_offres_expirees():
    """Archivage automatique des offres dont la date limite est dépassée."""
    offres_expirees = JobOffer.objects.filter(status='PUBLIE', application_deadline__lt=timezone.now().date())
    count = offres_expirees.update(status='EXPIRE')
    return f"{count} offre(s) archivée(s)."

@shared_task
def nettoyer_documents_kyc_refuses():
    """Suppression automatique des documents KYC refusés depuis plus de 30 jours."""
    limite = timezone.now() - timedelta(days=30)
    dossiers = DossierKYC.objects.filter(statut=DossierKYC.STATUT_REFUSE, date_traitement__lt=limite)
    count = 0
    for dossier in dossiers:
        for champ in [dossier.piece_recto, dossier.piece_verso, dossier.selfie]:
            if champ:
                champ.delete(save=False)
        count += 1
    return f"{count} dossier(s) KYC nettoyé(s)."

@shared_task
def rapport_hebdomadaire_admin():
    """Génère le rapport global de la semaine écoulée et l'envoie par email à tous les admins."""
    from dashboard.models import RapportAdmin
    from dashboard.reports import calculer_rapport, generer_pdf_rapport

    date_fin = timezone.now().date()
    date_debut = date_fin - timedelta(days=7)

    nombre, details = calculer_rapport('GLOBAL', date_debut, date_fin)
    pdf_file = generer_pdf_rapport('Rapport global (système entier)', date_debut, date_fin, nombre, details)

    rapport = RapportAdmin.objects.create(
        type_rapport='GLOBAL',
        date_debut=date_debut,
        date_fin=date_fin,
        nombre=nombre,
        automatique=True,
    )
    rapport.fichier_pdf.save(pdf_file.name, pdf_file)

    destinataires = list(User.objects.filter(role=User.ROLE_ADMIN).values_list('email', flat=True))
    if destinataires:
        email = EmailMessage(
            subject=f"DeepHire — Rapport hebdomadaire du {date_debut.strftime('%d/%m')} au {date_fin.strftime('%d/%m/%Y')}",
            body=f"Bonjour,\n\nVeuillez trouver ci-joint le rapport d'activité de la semaine écoulée ({nombre} événements au total).\n\nL'équipe DeepHire",
            from_email='noreply@deephire.dev',
            to=destinataires,
        )
        rapport.fichier_pdf.open('rb')
        email.attach(f"rapport_hebdomadaire.pdf", rapport.fichier_pdf.read(), 'application/pdf')
        rapport.fichier_pdf.close()
        email.send(fail_silently=True)

    return f"Rapport envoyé à {len(destinataires)} administrateur(s)."