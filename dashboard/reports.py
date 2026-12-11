"""Module dashboard/reports.py."""

from io import BytesIO
from django.core.files.base import ContentFile
from accounts.models import User
from applications.models import Candidature
from kyc.models import DossierKYC
from jobs.models import JobOffer
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm

def calculer_rapport(type_rapport, date_debut, date_fin):
    """Retourne (nombre_total, détails) pour un type de rapport sur une période."""

    if type_rapport == 'INSCRIPTIONS':
        qs = User.objects.filter(date_joined__date__range=(date_debut, date_fin))
        return qs.count(), {
            'Candidats': qs.filter(role=User.ROLE_CANDIDAT).count(),
            'Recruteurs': qs.filter(role=User.ROLE_RECRUTEUR).count(),
        }

    if type_rapport == 'CANDIDATURES':
        qs = Candidature.objects.filter(date_candidature__date__range=(date_debut, date_fin))
        return qs.count(), {
            'En attente': qs.filter(statut=Candidature.STATUT_EN_ATTENTE).count(),
            'Présélectionnées': qs.filter(statut=Candidature.STATUT_PRESELECTIONNE).count(),
            'Acceptées': qs.filter(statut=Candidature.STATUT_ACCEPTE).count(),
            'Refusées': qs.filter(statut=Candidature.STATUT_REFUSE).count(),
        }

    if type_rapport == 'KYC':
        qs = DossierKYC.objects.filter(date_soumission__date__range=(date_debut, date_fin))
        return qs.count(), {
            'Validés': qs.filter(statut=DossierKYC.STATUT_VALIDE).count(),
            'Refusés': qs.filter(statut=DossierKYC.STATUT_REFUSE).count(),
            'En attente': qs.filter(statut=DossierKYC.STATUT_EN_ATTENTE).count(),
        }

    if type_rapport == 'OFFRES':
        qs = JobOffer.objects.filter(date_creation__date__range=(date_debut, date_fin))
        return qs.count(), {
            'Publiées': qs.filter(status='PUBLIE').count(),
            'Brouillons': qs.filter(status='BROUILLON').count(),
            'Expirées': qs.filter(status='EXPIRE').count(),
        }

    if type_rapport == 'GLOBAL':
        total, details = 0, {}
        for sous_type in ['INSCRIPTIONS', 'CANDIDATURES', 'KYC', 'OFFRES']:
            n, d = calculer_rapport(sous_type, date_debut, date_fin)
            details[sous_type] = {'total': n, **d}
            total += n
        return total, details

    return 0, {}


def generer_pdf_rapport(type_rapport_display, date_debut, date_fin, nombre, details):
    """Construit un PDF en mémoire et le retourne comme ContentFile (utilisable en pièce jointe email ou FileField)."""
    

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("DeepHire — Rapport d'activité", styles['Title']),
        Paragraph(f"{type_rapport_display} · du {date_debut.strftime('%d/%m/%Y')} au {date_fin.strftime('%d/%m/%Y')}", styles['Normal']),
        Spacer(1, 0.5 * cm),
        Paragraph(f"Total : {nombre}", styles['Heading2']),
        Spacer(1, 0.5 * cm),
    ]

    def bloc_details(titre, sous_details):
        """Bloc details."""
        rows = [[titre, '']] + [[k, str(v)] for k, v in sous_details.items() if k != 'total']
        table = Table(rows, colWidths=[10 * cm, 4 * cm])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A5F')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('SPAN', (0, 0), (-1, 0)),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        return table

    if type_rapport_display == 'Rapport global (système entier)':
        libelles = {'INSCRIPTIONS': 'Inscriptions', 'CANDIDATURES': 'Candidatures', 'KYC': 'Vérifications KYC', 'OFFRES': 'Offres publiées'}
        for cle, sous in details.items():
            elements.append(bloc_details(f"{libelles[cle]} ({sous['total']})", sous))
            elements.append(Spacer(1, 0.4 * cm))
    else:
        elements.append(bloc_details("Répartition", details))

    doc.build(elements)
    buffer.seek(0)
    return ContentFile(buffer.read(), name=f"rapport_{type_rapport_display.lower().replace(' ', '_')}.pdf")