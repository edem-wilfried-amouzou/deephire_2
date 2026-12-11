"""Module notifications/views.py."""

from django.shortcuts import render
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings



def mail(request):
    """Mail."""
    print("dd")
    return render(request, 'emails/bienvenu.html', {})




def bienvenu_mail(destinataire_email, donnees):
    """Bienvenu mail."""
    sujet = "Bienvenue sur notre plateforme !"
    
    # CHEMIN VERS VOTRE TEMPLATE (relatif au dossier 'templates')
    chemin_template = 'emails/bienvenu.html'
    
    # 1. render_to_string prend le CHEMIN et le CONTEXTE (vos données)
    #    et produit la chaîne HTML complète.
    html_content = render_to_string(chemin_template, donnees)
    
    # 2. Conversion en texte brut (pour la version fallback)
    text_content = strip_tags(html_content)
    
    # 3. Préparation et envoi du mail
    email = EmailMultiAlternatives(
    subject=sujet,
    body=text_content,
    from_email=settings.EMAIL_HOST_USER, # Adresse Gmail explicite
    to=[destinataire_email]
)
    email.attach_alternative(html_content, "text/html")

    # Force l'envoi avec les identifiants
    email.send(fail_silently=False)
    email.send()

def postuler_mail(destinataire_email, donnees):
    """Postuler mail."""
    sujet = "Votre candidature a été soumise avec succès !"
    chemin_template = 'emails/postuler_offre.html'
    html_content = render_to_string(chemin_template, donnees)
    text_content = strip_tags(html_content)
    
    email = EmailMultiAlternatives(
        subject=sujet,
        body=text_content,
        from_email=settings.EMAIL_HOST_USER, 
        to=[destinataire_email]
    )
    email.attach_alternative(html_content, "text/html")

    email.send(fail_silently=False)


def soumettre_kyc_mail(destinataire_email, donnees):
    """Soumettre kyc mail."""
    sujet = "Demande de KYC soumise avec succès !"
    chemin_template = 'emails/soumettre_kyc.html'
    html_content = render_to_string(chemin_template, donnees)
    text_content = strip_tags(html_content)
    email = EmailMultiAlternatives(
        subject=sujet,
        body=text_content,
        from_email=settings.EMAIL_HOST_USER,
        to=[destinataire_email]
    )
    email.attach_alternative(html_content, "text/html")

    email.send(fail_silently=False)

def candidature_preselectionner_mail(destinataire_email, donnees):
    """Candidature preselectionner mail."""
    sujet = "Félicitations ! Votre candidature a été préselectionnée."
    chemin_template = 'emails/candidature_preselectionner.html'
    html_content = render_to_string(chemin_template, donnees)
    text_content = strip_tags(html_content)
    
    email = EmailMultiAlternatives(
        subject=sujet,
        body=text_content,
        from_email=settings.EMAIL_HOST_USER,
        to=[destinataire_email]
    )
    email.attach_alternative(html_content, "text/html")

    email.send(fail_silently=False)

def candidature_refuser_mail(destinataire_email, donnees):
    """Candidature refuser mail."""
    sujet = "Désolé ! Votre candidature a été refusée."
    chemin_template = 'emails/candidature_refuser.html'
    html_content = render_to_string(chemin_template, donnees)
    text_content = strip_tags(html_content)
    
    email = EmailMultiAlternatives(
        subject=sujet,
        body=text_content,
        from_email=settings.EMAIL_HOST_USER,
        to=[destinataire_email]
    )
    email.attach_alternative(html_content, "text/html")

    email.send(fail_silently=False)

def candidature_accepter_mail(destinataire_email, donnees):
    """Candidature accepter mail."""
    sujet = "Félicitations ! Votre candidature a été acceptée."
    chemin_template = 'emails/candidature_accepter.html'
    html_content = render_to_string(chemin_template, donnees)
    text_content = strip_tags(html_content)
    
    email = EmailMultiAlternatives(
        subject=sujet,
        body=text_content,
        from_email=settings.EMAIL_HOST_USER,
        to=[destinataire_email]
    )
    email.attach_alternative(html_content, "text/html")

    email.send(fail_silently=False)

def candidature_en_revision_mail(destinataire_email, donnees):
    """Candidature en revision mail."""
    sujet = "Votre candidature est en révision."
    chemin_template = 'emails/candidature_en_revision.html'
    html_content = render_to_string(chemin_template, donnees)
    text_content = strip_tags(html_content)
    
    email = EmailMultiAlternatives(
        subject=sujet,
        body=text_content,
        from_email=settings.EMAIL_HOST_USER,
        to=[destinataire_email]
    )
    email.attach_alternative(html_content, "text/html")

    email.send(fail_silently=False)

def valider_kyc_mail(destinataire_email, donnees):
    """Valider kyc mail."""
    sujet = "Votre KYC a été validé."
    chemin_template = 'emails/valider_kyc.html'
    html_content = render_to_string(chemin_template, donnees)
    text_content = strip_tags(html_content)
    email = EmailMultiAlternatives(
        subject=sujet,
        body=text_content,
        from_email=settings.EMAIL_HOST_USER,
        to=[destinataire_email]
    )
    email.attach_alternative(html_content, "text/html")

    email.send(fail_silently=False)

def refuser_kyc_mail(destinataire_email, donnees):
    """Refuser kyc mail."""
    sujet = "Votre KYC a été refusé."
    chemin_template = 'emails/refuser_kyc.html'
    html_content = render_to_string(chemin_template, donnees)
    text_content = strip_tags(html_content)
    email = EmailMultiAlternatives(
        subject=sujet,
        body=text_content,
        from_email=settings.EMAIL_HOST_USER,
        to=[destinataire_email]
    )
    email.attach_alternative(html_content, "text/html")

    email.send(fail_silently=False)