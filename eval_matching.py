import math
from pathlib import Path
from nlp.extraction import lire_cv, anonymiser, analyser_cv
from nlp.matching import classer_offres


def dcg_at_k(rels, k=5):
    return sum((2**r - 1) / math.log2(i + 2) for i, r in enumerate(rels[:k]))


def eval_classement(resultats, verite, cle_tri, k=5):
    tries = sorted(resultats, key=lambda r: r[cle_tri], reverse=True)
    rels_top_k = [verite.get(r["offre"]["id"], 0) for r in tries[:k]]

    precision = sum(1 for r in rels_top_k if r >= 1) / k
    toutes_rels = sorted(verite.values(), reverse=True)
    idcg = dcg_at_k(toutes_rels, k)
    ndcg = (dcg_at_k(rels_top_k, k) / idcg) if idcg > 0 else 0.0
    return precision, ndcg, [r["offre"]["id"] for r in tries[:k]]


tests = [
    {
        "chemin": "tests_cv/cv1_data.pdf",
        "type": "emploi",
        "domaine": "Tous",
        "verite": {
            "OFF001": 2, "OFF003": 2,
            "OFF011": 1, "OFF012": 1, "OFF013": 1, "OFF015": 1, "OFF009": 1, "OFF010": 1,
        },
    },
    {
        "chemin": "tests_cv/cv2_web.pdf",
        "type": "emploi",
        "domaine": "Tous",
        "verite": {
            "OFF017": 2, "OFF005": 2,
            "OFF018": 1, "OFF019": 1, "OFF002": 1, "OFF020": 1,
        },
    },
    {
        "chemin": "tests_cv/cv3_bi.pdf",
        "type": "emploi",
        "domaine": "Tous",
        "verite": {
            "OFF004": 2, "OFF014": 2,
            "OFF015": 1, "OFF048": 1,
        },
    },
    {
        "chemin": "tests_cv/cv4_finance.pdf",
        "type": "emploi",
        "domaine": "Tous",
        "verite": {
            "OFF049": 2, "OFF050": 2,
        },
    },
]

methodes = [("TF-IDF seul", "sim_tfidf"), ("E5 seul", "sim_e5"), ("Score hybride", "score")]
totaux = {nom: {"p": [], "ndcg": []} for nom, _ in methodes}

for t in tests:
    fichier = Path(t["chemin"])
    texte = anonymiser(lire_cv(fichier.name, fichier.read_bytes()))
    profil = analyser_cv(texte)
    resultats = classer_offres(texte, profil, t["type"], t["domaine"])

    print(f"\n=== {fichier.name} | profil détecté: exp={profil['experience']}, form={profil['formation']} ===")
    for nom, cle in methodes:
        p, ndcg, top5 = eval_classement(resultats, t["verite"], cle, k=5)
        totaux[nom]["p"].append(p)
        totaux[nom]["ndcg"].append(ndcg)
        print(f"  {nom:15s} -> Top5={top5} | P@5={p:.2f} | NDCG@5={ndcg:.2f}")

print("\n=== MOYENNES GLOBALES (Tableau 3.2) ===")
for nom, _ in methodes:
    p_moy = sum(totaux[nom]["p"]) / len(tests)
    ndcg_moy = sum(totaux[nom]["ndcg"]) / len(tests)
    print(f"  {nom:15s} -> Precision@5 moyenne = {p_moy:.2f} | NDCG@5 moyen = {ndcg_moy:.2f}")