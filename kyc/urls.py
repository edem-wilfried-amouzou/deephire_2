"""Module kyc/urls.py."""

from django.urls import path
from . import views

app_name = "kyc"

urlpatterns = [
    ####################### Candidat ###########################
    path("soumettre/", views.soumettre_kyc, name="soumettre"),
    path("ressayer/", views.ressayer_kyc, name="ressayer"),
    ####################### Admin ###########################
    path("valider/<int:dossier_id>/", views.valider_kyc, name="valider"),
    path("refuser/<int:dossier_id>/", views.refuser_kyc, name="refuser"),
]
