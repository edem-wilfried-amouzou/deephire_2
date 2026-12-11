"""Module applications/urls.py."""

from django.urls import path
from .views import *

app_name = 'applications'

urlpatterns = [


    ################# Candidat ####################
    path('postuler/<uuid:offre_id>/', postuler , name='postuler'),
    path('retirer/<uuid:candidature_id>/', retirer_candidature, name='retirer'),
    ################## Recruteur ##################
   
]