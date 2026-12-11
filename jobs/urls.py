"""Module jobs/urls.py."""

from django.urls import path
from . import views

app_name = 'jobs' 

urlpatterns = [

    ####################### Recruteur ###########################
    path("create/", views.creer_offre, name="create_offer"),
    path("modifier/<uuid:offre_id>/", views.modifier_offre, name="modifier_offre"),
]