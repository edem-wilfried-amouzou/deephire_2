"""Module accounts/views.py."""

from django.shortcuts import render,redirect
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.views import LoginView
from django.contrib.auth import authenticate, login
from django.urls import reverse_lazy, reverse
import requests
from .models import User
from notifications.views import bienvenu_mail
from django.db import transaction

def SignUpView(request):
    """Crée un compte utilisateur selon le rôle sélectionné.

    La vue contrôle la cohérence du mot de passe, l'unicité de l'email et
    l'envoi de l'email de bienvenue après validation transactionnelle.
    """
    template_name = 'sign_up.html'

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        pw1 = request.POST.get('password')
        pw2 = request.POST.get('password_confirm')
        role = request.POST.get('role')

        if pw1 != pw2:
            return render(request, template_name, {'erreur': 'Les mots de passe ne correspondent pas.'})
        
        if User.objects.filter(email=email).exists():
            return render(request, template_name, {'erreur': 'Un compte avec cet email existe déjà.'})

        try:
            validate_password(pw1)
        except ValidationError as e:
            return render(request, template_name, {'erreur': "; ".join(e.messages)})

        try:
            # 1. Utilisation d'une transaction atomique
            with transaction.atomic():
                user = User.objects.create_user(username=username, email=email, password=pw1)
                user.role = role
                user.save()

                email_context = {'nom': username}

                # 2. L'email est envoyé UNIQUEMENT une fois la transaction validée en BDD
                transaction.on_commit(lambda: bienvenu_mail(email, email_context))
            
            return redirect('accounts:login') 

        except Exception as e:
            return render(request, template_name, {'erreur': str(e)})

    return render(request, template_name)



class RoleBasedLoginView(LoginView):
    """Vue de connexion orientée role.

    Après connexion, l'utilisateur est dirigé vers le tableau de bord demandé
    selon son rôle métier (candidat, recruteur ou administrateur).
    """
    template_name = 'login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        """Retourne success url."""
        role = getattr(self.request.user, 'role', None)
        if role == User.ROLE_CANDIDAT:
            return reverse('dashboard:candidat_acceuil')
        elif role == User.ROLE_RECRUTEUR:
            return reverse('dashboard:recruteur_acceuil')
        elif role == User.ROLE_ADMIN:
            return reverse('dashboard:admin_acceuil')
        return reverse('home')
      
    