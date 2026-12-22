"""Lecture du CV, tokenisation et extraction des informations."""
import io
import json
import re

import docx
import pymupdf
import spacy
from spacy.matcher import PhraseMatcher

nlp = spacy.load("fr_core_news_md")


def lire_cv(nom, contenu):
    """Retourne le texte d'un CV (PDF ou DOCX) à partir de son contenu binaire."""
    if nom.lower().endswith(".pdf"):
        document = pymupdf.open(stream=contenu, filetype="pdf")
        return "\n".join(page.get_text() for page in document)
    document = docx.Document(io.BytesIO(contenu))
    lignes = [p.text for p in document.paragraphs]
    # Beaucoup de CV sont mis en page avec des tableaux
    for tableau in document.tables:
        for ligne in tableau.rows:
            lignes.extend(cellule.text for cellule in ligne.cells)
    return "\n".join(lignes)


def anonymiser(texte):
    """Masque les emails, les liens et les numéros de téléphone."""
    texte = re.sub(r"\S+@\S+\.\w+", "[EMAIL]", texte)
    texte = re.sub(r"(https?://|www\.)\S+", "[LIEN]", texte)
    texte = re.sub(r"(\+212|00212|\b0)[ .-]?[5-7]([ .-]?\d){8}\b", "[TELEPHONE]", texte)
    return texte


def pretraiter(texte):
    """Tokenise, retire la ponctuation et les mots vides, puis lemmatise."""
    doc = nlp(texte.lower())
    mots = [t.lemma_ for t in doc if not (t.is_stop or t.is_punct or t.is_space)]
    return " ".join(mots)


def extraire_competences(texte):
    """Cherche dans le texte les compétences de competences.json."""
    with open("data/competences.json", encoding="utf-8") as f:
        referentiel = json.load(f)
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    for competence, variantes in referentiel.items():
        matcher.add(competence, [nlp.make_doc(v) for v in variantes])
    doc = nlp.make_doc(texte)
    trouvees = {nlp.vocab.strings[id_] for id_, debut, fin in matcher(doc)}
    return sorted(trouvees)


def extraire_experience(texte):
    """Cherche une mention comme "2 ans d'expérience"."""
    motif = r"(\d+)\s*(?:ans?|années?|years?)\s*(?:d['’]\s*|of\s+)?exp"
    valeurs = [int(v) for v in re.findall(motif, texte.lower())]
    return max(valeurs, default=0)


def extraire_formation(texte):
    """Retourne le niveau d'études : 2, 3, 5 ou 0 si inconnu."""
    texte = texte.lower()
    niveaux = {
        5: r"bac\s*\+\s*5|\bmaster\b|ingénieur d['’]état|cycle ingénieur",
        3: r"bac\s*\+\s*3|\blicence\b|\bbachelor\b",
        2: r"bac\s*\+\s*2|\bdut\b|\bbts\b|\bdeug\b",
    }
    for niveau, motif in niveaux.items():
        if re.search(motif, texte):
            return niveau
    return 0


def analyser_cv(texte):
    """Construit le profil structuré du candidat."""
    return {
        "competences": extraire_competences(texte),
        "experience": extraire_experience(texte),
        "formation": extraire_formation(texte),
    }


def extraire_entites(texte):
    """NER : repère les personnes, organisations et lieux."""
    return [(e.text, e.label_) for e in nlp(texte).ents if e.label_ in ("PER", "ORG", "LOC")]