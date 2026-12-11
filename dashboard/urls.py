"""Module dashboard/urls.py."""

# dashboard/urls.py
from django.urls import path
from .views import *
from applications.views import *

# C'est le namespace pour l'application "dashboard"
app_name = 'dashboard' 
urlpatterns = [

    ####################### Admin Dashboard ########################
    path('admin/', admin_home_dash, name='admin_acceuil'),
    path('admin/kyc/', admin_kyc_dash, name='admin_kyc'),
    path('admin/profil/', admin_profil_dash, name='admin_profil'),
    path('admin/rapport/', admin_rapport_dash, name='admin_rapport'),
    path('admin/rapports/', rapports_admin, name='rapports_admin'),
    path('admin/rapports/<int:rapport_id>/telecharger/', telecharger_rapport, name='telecharger_rapport'),
    path('admin/rapports/<int:rapport_id>/supprimer/', supprimer_rapport, name='supprimer_rapport'),

    
    ####################### Recruteur Dashboard ########################

     
    path('recruteur/', recruteur_home_dash, name='recruteur_acceuil'),
    path('recruteur/candidatures_index/', recruteur_candidatures_dash, name='recruteur_candidatures'),
    path('recruteur/candidatures/<uuid:offre_id>/', recruteur_candidatures, name='recruteur_candidatures_offre'),
    path('recruteur/candidatures/refuser/<uuid:offre_id>/<uuid:candidature_id>/', refuser, name='refuser_candidature'),
    path('recruteur/candidatures/accepter/<uuid:offre_id>/<uuid:candidature_id>/', accepter, name='accepter_candidature'),
    path('recruteur/candidatures/preselectionner/<uuid:offre_id>/<uuid:candidature_id>/', preselectionner, name='preselectionner_candidature'),
    path('recruteur/candidatures/revision/<uuid:offre_id>/<uuid:candidature_id>/', mettre_en_revision, name='mettre_en_revision_candidature'),
    path('recruteur/offres/', recruteur_offres_dash, name='recruteur_offres'),
    path('recruteur/profil/', recruteur_profil_dash, name='recruteur_profil'),
    path('recruteur/offres/export/csv/', exporter_offres_csv, name='exporter_offres_csv'),
    path('recruteur/offres/export/pdf/', exporter_offres_pdf, name='exporter_offres_pdf'),
    path('recruteur/candidatures/<uuid:offre_id>/export/csv/', exporter_candidatures_csv, name='exporter_candidatures_csv'),
    path('recruteur/candidatures/<uuid:offre_id>/export/pdf/', exporter_candidatures_pdf, name='exporter_candidatures_pdf'),


    # ========================= Dashboard Candidat =========================
    path('candidat/', candidat_home_dash, name='candidat_acceuil'),
    path('candidat/offres/', candidat_offres_dash, name='candidat_offres'),
    path('candidat/profil/', candidat_profil_dash, name='candidat_profil'),
    path('candidat/kyc/', candidat_kyc_dash, name='candidat_kyc'),
    path('candidat/candidatures/', candidat_candidatures_dash, name='candidat_candidatures'),

    # ========================= Gestion des Expériences =========================
    path('candidat/experience/<int:index>/modifier/', modifier_experience, name='modifier_experience'),
    path('candidat/experience/<int:index>/supprimer/', supprimer_experience, name='supprimer_experience'),

    # ========================= Gestion des Formations =========================
    path('candidat/formation/<int:index>/modifier/', modifier_formation, name='modifier_formation'),
    path('candidat/formation/<int:index>/supprimer/', supprimer_formation, name='supprimer_formation'),

    # ========================= Gestion du CV =========================
    path('candidat/cv-status/', cv_status, name='cv_status'),
    path('candidat/cv-supprimer/', supprimer_cv, name='cv_supprimer'),
]