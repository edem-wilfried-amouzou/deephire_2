"""Module accounts/signals.py."""

# apps/accounts/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import Group
from .models import User, ProfilCandidat, ProfilRecruteur, ProfilAdmin

@receiver(post_save, sender=User)
def creer_profil_selon_type(sender, instance, created, **kwargs):
    
    """Creer profil selon type."""
    if created:
        if instance.is_superuser:
            return
        
        if instance.role == User.ROLE_CANDIDAT:
            ProfilCandidat.objects.create(user=instance)
            groupe = Group.objects.filter(name="Candidats").first()
            if groupe:
                instance.groups.add(groupe)
        elif instance.role == User.ROLE_RECRUTEUR:
            ProfilRecruteur.objects.create(user=instance)
            groupe = Group.objects.filter(name="Recruteurs").first()
            if groupe:
                instance.groups.add(groupe)
        elif instance.role == User.ROLE_ADMIN:
            ProfilAdmin.objects.create(user=instance)
            groupe = Group.objects.filter(name="Admins").first()
            if groupe:
                instance.groups.add(groupe)
            