// Gestion des toasts (notifications)
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `alert alert-${type} shadow-lg rounded-xl text-sm max-w-xs`;
    toast.innerHTML = `<span>${message}</span>`;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 5000);
}

// Ouvrir une modale
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.showModal();
}

// Fermer une modale
function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.close();
}

// Supprimer le CV via une requête AJAX
function supprimerCV() {
    if (!confirm('Êtes-vous sûr de vouloir supprimer votre CV ?')) {
        return;
    }

    fetch(window.DEEPHIRE_URLS.cvSupprimer, {
        method: 'POST',
        headers: {
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({}),
    })
    .then(response => response.json())
    .then(data => {
        if (data.ok) {
            // Masquer la zone du CV existant et afficher la zone de téléversement
            document.getElementById('cv-existing').classList.add('hidden');
            document.getElementById('cv-upload-zone').classList.remove('hidden');
            showToast('CV supprimé avec succès.', 'success');
        } else {
            showToast(data.erreur || 'Une erreur est survenue.', 'error');
        }
    })
    .catch(error => {
        showToast('Une erreur est survenue lors de la suppression.', 'error');
        console.error('Erreur:', error);
    });
}

// Gestion de l'upload du CV
function handleCVUpload() {
    const cvInput = document.getElementById('cv-input');
    const cvFilename = document.getElementById('cv-filename');
    const cvExisting = document.getElementById('cv-existing');
    const cvUploadZone = document.getElementById('cv-upload-zone');

    if (cvInput) {
        cvInput.addEventListener('change', function() {
            if (this.files.length > 0) {
                const filename = this.files[0].name;
                cvFilename.textContent = `Fichier sélectionné : ${filename}`;

                // Afficher le nom du fichier et masquer la zone de téléversement
                cvUploadZone.classList.add('hidden');
                cvExisting.classList.remove('hidden');
                document.getElementById('cv-existing-name').textContent = filename;
            }
        });
    }
}

// Initialisation des événements au chargement de la page
document.addEventListener('DOMContentLoaded', () => {
    // Fermer les modales en cliquant en dehors
    document.querySelectorAll('dialog').forEach(dialog => {
        dialog.addEventListener('click', (e) => {
            if (e.target === dialog) {
                closeModal(dialog.id);
            }
        });
    });

    // Gestion de l'upload du CV
    handleCVUpload();

    // Gestion des formulaires dans les modales uniquement.
    // Le formulaire de déconnexion du sidebar n'est pas un formulaire modal,
    // il ne doit pas être filtré ni branché par ce script de profil.
    document.querySelectorAll('dialog form').forEach(form => {
        form.addEventListener('submit', function(e) {
            const dialog = this.closest('dialog');
            if (dialog) {
                closeModal(dialog.id);
            }
        });
    });
});