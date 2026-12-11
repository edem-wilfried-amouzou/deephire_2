"""Module ratings/urls.py."""

from django.urls import path
from . import views

app_name = 'ratings'
urlpatterns = [
    path('noter/<uuid:candidature_id>/', views.noter_candidat, name='noter'),
]