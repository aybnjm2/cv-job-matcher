"""Compétences les plus demandées dans les offres (sans LLM)."""
from collections import Counter


def competences_demandees(offres, acquises, nombre=10):
    """Compte, pour chaque compétence, le nombre d'offres qui la citent."""
    compteur = Counter()
    for offre in offres:
        compteur.update(offre["competences_obligatoires"] + offre["competences_souhaitees"])
    return [{"competence": c,
             "Dans votre CV": n if c in acquises else 0,
             "À acquérir": 0 if c in acquises else n}
            for c, n in compteur.most_common(nombre)]