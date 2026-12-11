"""Module jobs/admin.py."""

from django.contrib import admin
from .models import JobOffer

class JobOffrerAdmin(admin.ModelAdmin):
    """Classe JobOffrerAdmin."""
    list_display = (
            'recruiter',  
            'title',
            'status',
            'description', 
            'required_skills', 
            'experience_level', 
            'contract_type', 
            'salary', 
            'location', 
            'application_deadline', 
            'selection_mode',  
            'preselection_score', 
            'kyc_required',
            )
    search_fields = ['title']
    ordering = ('date_creation',)

admin.site.register(JobOffer, JobOffrerAdmin)