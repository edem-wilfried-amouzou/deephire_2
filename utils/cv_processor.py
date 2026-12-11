"""Module utils/cv_processor.py."""

# utils/cv_processor.py
import re
import logging
import unicodedata

import pdfplumber
from docx import Document
from docx.oxml.ns import qn
from transformers import pipeline, AutoTokenizer
from sentence_transformers import SentenceTransformer
from django.conf import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Chargement des modèles (une seule fois par process)
# ---------------------------------------------------------------------------
_ner_pipeline = None
_jobbert_model = None
_vectorizer_model = None


def get_ner_pipeline():
    """
    Pipeline NER pour l'extraction d'entités du CV (nom, prénom, localisation).
    NB : JobBERT (TechWolf/JobBERT-v3) n'est PAS un modèle NER — c'est un
    SentenceTransformer entraîné pour comparer des titres de poste / compétences
    (voir get_jobbert_model ci-dessous).
    """
    global _ner_pipeline
    if _ner_pipeline is None:
        try:
            model_path = str(settings.NER_CV_MODEL_PATH)
            try:
                tokenizer = AutoTokenizer.from_pretrained(model_path, fix_mistral_regex=True)
            except TypeError:
                tokenizer = AutoTokenizer.from_pretrained(model_path)
            _ner_pipeline = pipeline(
                "ner",
                model=model_path,
                tokenizer=tokenizer,
                aggregation_strategy="simple",
                device=-1,  # CPU
            )
        except Exception as e:
            logger.error(f"Erreur lors du chargement du pipeline NER: {e}")
            raise
    return _ner_pipeline


def get_jobbert_model():
    """JobBERT-v3 : comparaison sémantique de titres de poste / compétences (matching CV <-> offres)."""
    global _jobbert_model
    if _jobbert_model is None:
        try:
            _jobbert_model = SentenceTransformer(str(settings.JOBBERT_MODEL_PATH))
        except Exception as e:
            logger.error(f"Erreur lors du chargement de JobBERT: {e}")
            raise
    return _jobbert_model


def get_vectorizer_model():
    """Modèle de vectorisation multilingue du profil, chargé une seule fois."""
    global _vectorizer_model
    if _vectorizer_model is None:
        try:
            _vectorizer_model = SentenceTransformer(str(settings.VECTORIZER_MODEL_PATH))
        except Exception as e:
            logger.error(f"Erreur lors du chargement du modèle de vectorisation: {e}")
            raise
    return _vectorizer_model


# ---------------------------------------------------------------------------
# Extraction du texte brut (PDF / DOCX)
# ---------------------------------------------------------------------------
def extract_text_from_file(cv_file):
    """Extrait le texte brut d'un fichier PDF ou DOCX."""
    text = ""
    try:
        if cv_file.name.endswith('.pdf'):
            with pdfplumber.open(cv_file) as pdf:
                text = "\n".join([page.extract_text() or "" for page in pdf.pages])
        elif cv_file.name.endswith(('.doc', '.docx')):
            doc = Document(cv_file)
            morceaux = [para.text for para in doc.paragraphs if para.text.strip()]
            # doc.paragraphs ignore le texte placé dans des tableaux.
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for para in cell.paragraphs:
                            if para.text.strip():
                                morceaux.append(para.text)
            # De nombreux templates de CV (ex. modèles à colonnes) placent tout leur
            # contenu dans des zones de texte flottantes, invisibles pour paragraphs/tables.
            for txbx in doc.element.body.iter(qn('w:txbxContent')):
                for para in txbx.iter(qn('w:p')):
                    texte_para = "".join(node.text or "" for node in para.iter(qn('w:t')))
                    if texte_para.strip():
                        morceaux.append(texte_para)
            # Déduplication en préservant l'ordre (Word duplique souvent le texte des
            # zones de texte via mc:AlternateContent : version moderne + version de secours).
            vus = set()
            morceaux_uniques = []
            for m in morceaux:
                m_clean = m.strip()
                if m_clean and m_clean not in vus:
                    vus.add(m_clean)
                    morceaux_uniques.append(m_clean)
            text = "\n".join(morceaux_uniques)
        else:
            raise ValueError("Type de fichier non supporté (PDF ou DOCX uniquement).")
    except Exception as e:
        logger.error(f"Erreur lors de l'extraction du texte: {e}")
        raise ValueError(f"Erreur lors de l'extraction du texte: {str(e)}")
    return text


def clean_text(text):
    """Nettoie le texte : caractères spéciaux et espaces superflus."""
    if not text:
        return ""
    text = re.sub(r'[^\w\s\-.,()/]', ' ', text, flags=re.UNICODE)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def _normalize(line):
    """Minuscule, sans accents, sans ponctuation — pour comparer une ligne à un en-tête connu."""
    line = unicodedata.normalize('NFKD', line).encode('ascii', 'ignore').decode('ascii')
    line = re.sub(r'[^a-z0-9\s]', ' ', line.lower())
    return re.sub(r'\s+', ' ', line).strip()


# ---------------------------------------------------------------------------
# Détection des en-têtes de section — LA source principale d'erreurs dans
# l'ancienne version : elle considérait qu'une ligne CONTENANT un mot-clé
# (ex. "at", "de ", "à ") était un changement de section, ce qui déclenchait
# des faux positifs sur presque n'importe quelle phrase et mélangeait tout.
#
# Ici, une ligne n'est un en-tête que si elle CORRESPOND (après normalisation)
# à un intitulé de section connu, et qu'elle est courte (les en-têtes ne sont
# jamais des phrases complètes).
# ---------------------------------------------------------------------------
SECTION_HEADERS = {
    'bio': [
        "profil", "a propos", "a propos de moi", "presentation", "objectif",
        "objectif professionnel", "resume", "summary", "about", "about me",
        "professional summary", "profil professionnel", "qui suis je",
    ],
    'experience': [
        "experience professionnelle", "experiences professionnelles",
        "experience", "experiences", "parcours professionnel", "parcours",
        "emplois", "historique professionnel", "professional experience",
        "work experience", "employment history", "career history",
    ],
    'formation': [
        "formation", "formations", "formation academique",
        "parcours academique", "parcours scolaire", "education",
        "academic background", "diplomes", "etudes", "cursus",
    ],
    'langue': [
        "langues", "langue", "languages", "competences linguistiques",
        "language skills",
    ],
    'competence': [
        "competences", "competence", "skills", "competences techniques",
        "technical skills", "competences cles", "key skills",
        "competences et outils",
    ],
    'autre': [
        "centres d interet", "loisirs", "references", "certifications",
        "projets", "contact",
    ],
}
_ALL_HEADERS = {norm: section for section, variants in SECTION_HEADERS.items() for norm in variants}


def detect_section(line):
    """Détecte section."""
    stripped = line.strip()
    if not stripped or len(stripped) > 60 or stripped.endswith('.'):
        return None
    norm = _normalize(stripped)
    if norm in _ALL_HEADERS:
        return _ALL_HEADERS[norm]
    # Tolère "1. Compétences", "Compétences :", "Compétences techniques et outils"
    for header_norm, section in _ALL_HEADERS.items():
        if norm.startswith(header_norm) or norm == header_norm:
            return section
    return None


_EMAIL_RE = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
# Formats internationaux (ex. Togo : +228 70914005) : indicatif optionnel + 8 à 15 chiffres,
# séparés par espaces/points/tirets.
_PHONE_RE = re.compile(r'\+?\d[\d\s.\-]{6,17}\d')
_DATE_RANGE_RE = re.compile(
    r'(\d{4}|[a-zA-Zéû]+\s+\d{4})\s*[-–—àto]{1,4}\s*'
    r'(\d{4}|[a-zA-Zéû]+\s+\d{4}|présent|present|aujourd\'?hui|today|en cours)',
    re.IGNORECASE
)


def _is_contact_line(line):
    """Une ligne d'en-tête (email, téléphone, adresse) — à exclure de la bio/description."""
    return bool(_EMAIL_RE.search(line) or _PHONE_RE.search(line))


def _split_into_blocks(lines):
    """
    Regroupe les lignes du CV par section, à partir des en-têtes détectés par
    `detect_section`. Tout ce qui précède le premier en-tête connu est rangé
    dans 'entete' (nom, contact...) : c'est là qu'on ira chercher la bio en
    dernier recours si aucune section 'profil/à propos' explicite n'existe.
    """
    blocks = {'entete': []}
    current = 'entete'
    for line in lines:
        section = detect_section(line)
        if section:
            current = section
            blocks.setdefault(current, [])
            continue
        blocks.setdefault(current, []).append(line)
    return blocks


def _extract_bio(blocks, texte_brut):
    """Bio = section 'profil/à propos' si elle existe, sinon 1er paragraphe substantiel du header, sinon fallback global."""
    if blocks.get('bio'):
        texte = " ".join(l for l in blocks['bio'] if not _is_contact_line(l))
        if texte.strip():
            return clean_text(texte)[:800]

    # Fallback : premier paragraphe substantiel de l'en-tête (avant la 1re section connue),
    # en excluant les lignes de contact (email/téléphone) et les lignes trop courtes (nom, titre de poste seul).
    candidates = [l for l in blocks.get('entete', []) if not _is_contact_line(l) and len(l) > 60]
    if candidates:
        return clean_text(candidates[0])[:800]

    return ""


def _split_entries_by_date(lines):
    """
    Découpe le bloc de lignes d'une section (expérience ou formation) en
    entrées distinctes, en utilisant les plages de dates comme séparateurs
    (chaque nouvelle plage de dates = une nouvelle expérience/formation).
    C'est plus fiable que l'ancienne version qui traitait chaque ligne
    indépendamment (elle "oubliait" les expériences sans mot-clé déclencheur).
    """
    entries = []
    current = {}
    for line in lines:
        if _is_contact_line(line):
            continue
        date_match = _DATE_RANGE_RE.search(line)
        if date_match:
            if current:
                entries.append(current)
            current = {'debut': date_match.group(1), 'fin': date_match.group(2)}
            # Le reste de la ligne (hors dates) contient parfois le poste/titre.
            reste = (line[:date_match.start()] + " " + line[date_match.end():]).strip(" -–—,")
            if reste:
                current['titre_ligne'] = clean_text(reste)
            continue

        if not current:
            # Pas encore de date rencontrée : on démarre quand même une entrée provisoire,
            # pour ne pas perdre une expérience/formation sans date explicite.
            current = {}

        for sep in (' chez ', ' at ', ' à ', ' - '):
            if sep in line:
                gauche, _, droite = line.partition(sep)
                if 'poste' not in current and 'titre' not in current:
                    current['poste'] = clean_text(gauche)
                    current['entreprise'] = clean_text(droite)
                    break
        else:
            current.setdefault('description', "")
            ligne_clean = line.strip()
            if ligne_clean and ligne_clean not in current['description']:
                current['description'] = (current['description'] + " " + ligne_clean).strip()

    if current:
        entries.append(current)

    # Nettoyage final : si aucun 'poste' détecté mais un 'titre_ligne' capturé sur la ligne de date.
    for e in entries:
        if 'poste' not in e and 'titre_ligne' in e:
            e['poste'] = e.pop('titre_ligne')
        else:
            e.pop('titre_ligne', None)
        if 'description' in e:
            e['description'] = clean_text(e['description'])
    return entries


def _extract_langues(lines):
    """ extract langues."""
    langues = []
    seen = set()
    for line in lines:
        if _is_contact_line(line) or not line.strip():
            continue
        match = re.match(r'^([\w\s]+?)\s*[:;,-]\s*([\w\s()]+)$', line.strip(), re.IGNORECASE | re.UNICODE)
        if match:
            nom, niveau = clean_text(match.group(1)), clean_text(match.group(2))
        elif len(line.split()) <= 3:
            nom, niveau = clean_text(line), "Non précisé"
        else:
            continue
        key = nom.lower()
        if nom and key not in seen:
            seen.add(key)
            langues.append({'nom': nom, 'niveau': niveau})
    return langues


def _extract_competences(lines):
    """ extract competences."""
    competences = []
    for line in lines:
        if _is_contact_line(line) or not line.strip():
            continue
        # Une ligne de compétences contient souvent plusieurs items séparés par virgule/• /|.
        for item in re.split(r'[,•|/]', line):
            item_clean = clean_text(item)
            if item_clean and item_clean.lower() not in [c.lower() for c in competences]:
                competences.append(item_clean)
    return competences


# ---------------------------------------------------------------------------
# Extraction principale
# ---------------------------------------------------------------------------
def extract_entities_from_cv(text):
    """
    Extrait les entités du CV et retourne un dict :
    nom, prenom, bio, localisation, telephone, email,
    competences (liste), experiences (liste de dicts),
    formations (liste de dicts), langues (liste de dicts).
    """
    try:
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        blocks = _split_into_blocks(lines)

        data = {
            'nom': "", 'prenom': "", 'bio': "", 'localisation': "",
            'telephone': "", 'email': "",
            'competences': [], 'experiences': [], 'formations': [], 'langues': [],
        }

        # --- Nom / prénom / localisation via NER (sur l'en-tête uniquement : c'est là
        # qu'ils apparaissent presque toujours, et ça évite de confondre avec un nom
        # d'entreprise ou d'école cité plus loin dans le CV).
        entete_text = "\n".join(blocks.get('entete', [])) or "\n".join(lines[:10])
        try:
            ner_pipeline = get_ner_pipeline()
            entities = ner_pipeline(entete_text)
            for entity in entities:
                label = entity['entity_group']
                word = clean_text(entity['word'])
                if label == "PER" and not data['nom'] and not data['prenom']:
                    parts = word.split()
                    if len(parts) >= 2:
                        data['prenom'], data['nom'] = parts[0], " ".join(parts[1:])
                    else:
                        data['nom'] = word
                elif label == "LOC" and not data['localisation']:
                    data['localisation'] = word
        except Exception as e:
            logger.warning(f"NER indisponible ou en échec, on continue sans : {e}")

        # --- Email / téléphone (regex sur tout le texte, plus fiable que le NER)
        emails = _EMAIL_RE.findall(text)
        if emails:
            data['email'] = emails[0]
        for candidat in _PHONE_RE.findall(text):
            nb_chiffres = len(re.sub(r'\D', '', candidat))
            if 8 <= nb_chiffres <= 15:
                data['telephone'] = candidat.strip()
                break

        # --- Bio, expériences, formations, langues, compétences : par bloc de section,
        # plus précis que l'ancienne approche ligne par ligne sans regroupement.
        data['bio'] = _extract_bio(blocks, text)
        data['experiences'] = _split_entries_by_date(blocks.get('experience', []))
        data['formations'] = _split_entries_by_date(blocks.get('formation', []))
        data['langues'] = _extract_langues(blocks.get('langue', []))
        data['competences'] = _extract_competences(blocks.get('competence', []))

        return data
    except Exception as e:
        logger.error(f"Erreur lors de l'extraction des entités: {e}")
        raise ValueError(f"Erreur lors de l'extraction des entités: {str(e)}")


def vectorize_profile(profil_candidat):
    """Vectorise le profil avec le modèle multilingue configuré (settings.VECTORIZER_MODEL_PATH)."""
    try:
        vectorizer_model = get_vectorizer_model()
        texte = f"""
        {profil_candidat.nom or ''} {profil_candidat.prenom or ''}
        {profil_candidat.bio or ''}
        {profil_candidat.localisation or ''}
        {" ".join(profil_candidat.competences or [])}
        {" ".join([exp.get('poste', '') for exp in profil_candidat.experiences or []])}
        {" ".join([f.get('titre', f.get('poste', '')) for f in profil_candidat.formations or []])}
        {" ".join([l.get('nom', '') for l in profil_candidat.langues or []])}
        """
        return vectorizer_model.encode(texte).tolist()
    except Exception as e:
        logger.error(f"Erreur lors de la vectorisation: {e}")
        raise ValueError(f"Erreur lors de la vectorisation: {str(e)}")


def vectorize_job_title_and_skills(intitule_poste, competences):
    """
    Vectorise un intitulé de poste + compétences avec JobBERT-v3, pour le matching
    CV <-> offres. Ne pas lui passer un texte libre long (CV complet, description d'offre).
    """
    try:
        jobbert_model = get_jobbert_model()
        texte = f"{intitule_poste or ''}, {', '.join(competences or [])}"
        return jobbert_model.encode(texte).tolist()
    except Exception as e:
        logger.error(f"Erreur lors de la vectorisation JobBERT: {e}")
        raise ValueError(f"Erreur lors de la vectorisation JobBERT: {str(e)}")


def vectorize_job_offer(title, required_skills):
    """
    Vectorise une offre d'emploi (titre + compétences) avec le
    MÊME modèle multilingue que `vectorize_profile` (settings.VECTORIZER_MODEL_PATH).

    C'est volontaire : pour pouvoir comparer un vecteur de profil candidat et
    un vecteur d'offre par similarité cosinus, les deux doivent être produits
    par le même modèle d'embedding. `vectorize_job_title_and_skills` (JobBERT)
    sert à un usage différent et ne doit pas être utilisé pour ce matching-là.
    """
    try:
        vectorizer_model = get_vectorizer_model()
        texte = f"""
        {title or ''}
        {" ".join(required_skills or [])}
        """
        return vectorizer_model.encode(texte).tolist()
    except Exception as e:
        logger.error(f"Erreur lors de la vectorisation de l'offre: {e}")
        raise ValueError(f"Erreur lors de la vectorisation de l'offre: {str(e)}")