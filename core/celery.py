"""Module core/celery.py."""

import os
from celery import Celery
from celery.schedules import crontab


# Définir le module de settings Django par défaut
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

app = Celery('core')

# Charger les configurations depuis settings.py
app.config_from_object('django.conf:settings', namespace='CELERY')

# Découvrir les tâches dans tous les apps Django
app.autodiscover_tasks()


app.conf.beat_schedule = {
    'archiver-offres-chaque-nuit': {
        'task': 'notifications.tasks.archiver_offres_expirees',
        'schedule': crontab(hour=0, minute=0), # Tous les jours à minuit
    },
    'nettoyer-kyc-mensuel': {
        'task': 'notifications.tasks.nettoyer_documents_kyc_refuses',
        'schedule': crontab(hour=2, minute=0, day_of_week=0), # Tous les dimanches à 2h
    },

    'rapport-hebdomadaire-admin': {
    'task': 'notifications.tasks.rapport_hebdomadaire_admin',
    'schedule': crontab(day_of_week='friday', hour=8, minute=0),  # tous les vendredis à 8h
    },
}