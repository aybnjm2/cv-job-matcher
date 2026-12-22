"""Comparaison entre le CV et les offres."""
import json

from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from nlp.extraction import pretraiter

modele = SentenceTransformer("intfloat/multilingual-e5-small")

# Valeurs à ajuster après des essais sur plusieurs CV
SIM_MIN, SIM_MAX = 0.70, 0.95


def charger_offres():
    with open("data/offres.json", encoding="utf-8") as f:
        return json.load(f)


def texte_offre(offre):
    competences = offre["competences_obligatoires"] + offre["competences_souhaitees"]
    return f"{offre['titre']}. {offre['description']} Compétences : {', '.join(competences)}"


def decouper(texte, taille=400):
    """Découpe le texte en morceaux de 400 tokens (E5 en accepte 512 au maximum)."""
    ids = modele.tokenizer.encode(texte, add_special_tokens=False)
    return [modele.tokenizer.decode(ids[i:i + taille]) for i in range(0, len(ids), taille)]


def similarites_e5(texte_cv, offres):
    morceaux = ["query: " + m for m in decouper(texte_cv)]
    passages = ["passage: " + texte_offre(o) for o in offres]
    v_cv = modele.encode(morceaux, normalize_embeddings=True)
    v_offres = modele.encode(passages, normalize_embeddings=True)
    # Pour chaque offre, on garde le morceau du CV le plus proche
    return cosine_similarity(v_cv, v_offres).max(axis=0)


def similarites_tfidf(texte_cv, offres):
    """Méthode de référence, à comparer avec E5 dans le rapport."""
    documents = [pretraiter(texte_cv)] + [pretraiter(texte_offre(o)) for o in offres]
    matrice = TfidfVectorizer().fit_transform(documents)
    return cosine_similarity(matrice[0], matrice[1:])[0]


def couverture(demandees, acquises):
    """Proportion des compétences demandées que le candidat possède."""
    if not demandees:
        return 1.0
    return len(set(demandees) & set(acquises)) / len(demandees)


def filtrer_offres(type_offre, domaine):
    return [o for o in charger_offres()
            if o["type"] == type_offre and domaine in ("Tous", o["domaine"])]


def classer_offres(texte_cv, profil, type_offre, domaine):
    offres = filtrer_offres(type_offre, domaine)
    if not offres:
        return []
    e5 = similarites_e5(texte_cv, offres)
    tfidf = similarites_tfidf(texte_cv, offres)
    resultats = []

    for offre, sim, sim_tfidf in zip(offres, e5, tfidf):
        s_sem = min(max((float(sim) - SIM_MIN) / (SIM_MAX - SIM_MIN), 0), 1)
        s_comp = (0.8 * couverture(offre["competences_obligatoires"], profil["competences"])
                  + 0.2 * couverture(offre["competences_souhaitees"], profil["competences"]))
        exp_min = offre["experience_min_annees"]
        s_exp = min(profil["experience"] / exp_min, 1) if exp_min else 1
        s_form = min(profil["formation"] / offre["niveau_formation"], 1)

        score = 0.40 * s_sem + 0.35 * s_comp + 0.15 * s_exp + 0.10 * s_form
        manquantes = [c for c in offre["competences_obligatoires"] + offre["competences_souhaitees"]
                      if c not in profil["competences"]]
        obligatoires_ok = set(offre["competences_obligatoires"]) <= set(profil["competences"])

        if score >= 0.75 and obligatoires_ok:
            categorie = "compatible"
        elif score >= 0.50:
            categorie = "accessible"
        else:
            categorie = "eloignee"

        resultats.append({"offre": offre, "score": score, "categorie": categorie,
                          "manquantes": manquantes, "sim_e5": float(sim),
                          "sim_tfidf": float(sim_tfidf)})

    return sorted(resultats, key=lambda r: r["score"], reverse=True)