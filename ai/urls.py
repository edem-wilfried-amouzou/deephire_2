"""Module ai/urls.py."""

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # ... tes autres URLs ...
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)