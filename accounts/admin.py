"""Module accounts/admin.py."""

from django.contrib import admin
from .models import User, ProfilCandidat, ProfilRecruteur, ProfilAdmin


class UserAdmin(admin.ModelAdmin):
    """
    Le formulaire par défaut de admin.ModelAdmin n'appelle jamais
    set_password() : il enregistre le mot de passe saisi tel quel, en clair,
    dans le champ `password`. Résultat : authenticate() ne reconnaissait
    plus jamais ce mot de passe, donc IMPOSSIBLE de se connecter avec un
    compte créé depuis ce panel d'admin (surtout visible pour les ADMIN,
    seuls comptes créés uniquement via ce panel).

    Fix minimal : on garde le ModelAdmin classique tel quel, et on
    intercepte juste save_model() pour hasher le mot de passe si le champ
    a été saisi/modifié dans le formulaire.
    """
    list_display = ('username', 'email', 'role', 'is_staff', 'is_active', 'date_joined', 'last_login', 'is_superuser')
    search_fields = ('username', 'email', 'role')
    ordering = ('username',)

    def save_model(self, request, obj, form, change):
        """Enregistre model."""
        if 'password' in form.changed_data:
            obj.set_password(obj.password)
        super().save_model(request, obj, form, change)

class ProfilCandidatAdmin(admin.ModelAdmin):
    """Classe ProfilCandidatAdmin."""
    list_display = ('user',)
    search_fields = ('user__username', 'user__email')
    ordering = ('user__username',)

class ProfilRecruteurAdmin(admin.ModelAdmin):
    """Classe ProfilRecruteurAdmin."""
    list_display = ('user',)
    search_fields = ('user__username', 'user__email')
    ordering = ('user__username',)

class ProfilAdminAdmin(admin.ModelAdmin):
    """Classe ProfilAdminAdmin."""
    list_display = ('user',)
    search_fields = ('user__username', 'user__email')
    ordering = ('user__username',)

admin.site.register(User, UserAdmin)
admin.site.register(ProfilCandidat, ProfilCandidatAdmin)
admin.site.register(ProfilRecruteur, ProfilRecruteurAdmin)
admin.site.register(ProfilAdmin, ProfilAdminAdmin)