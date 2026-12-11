import os
import sys
import django

# 1. Connecter le projet Django au PATH Python
sys.path.insert(0, os.path.abspath('../..'))

# 2. Configurer le module de settings Django (pointe sur core.settings)
os.environ['DJANGO_SETTINGS_MODULE'] = 'core.settings'
django.setup()

# -- Project information -----------------------------------------------------
project = 'DeepHire'
copyright = '2026, Edem Wilfried AMOUZOU'
author = 'Edem Wilfried AMOUZOU'
release = '1.0'

# -- General configuration ---------------------------------------------------
extensions = [
    'sphinx.ext.autodoc',     # Lit les docstrings du code
    'sphinx.ext.viewcode',    # Ajoute un lien vers le code source
    'sphinx.ext.napoleon',    # Supporte les formats de docstrings Google/NumPy
]

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

language = 'fr'

# -- Options for HTML output -------------------------------------------------
html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']