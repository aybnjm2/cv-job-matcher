from pathlib import Path
from nlp.extraction import lire_cv, anonymiser, extraire_competences

# 1. Renseignez ici les chemins de vos CV et la vérité terrain correspondante
tests = [
    ("tests_cv/cv1_data.pdf", {
        "Python", "SQL", "Java", "Machine Learning", "Deep Learning",
        "Data Analysis", "Data Visualization", "Statistiques", "NLP", "Git", "Anglais"
    }),
    ("tests_cv/cv2_web.pdf", {
        "JavaScript", "HTML/CSS", "SQL", "React", "Node.js", "API REST", "Git", "Anglais"
        # Ajoutez "UI/UX" ici uniquement si le terme UI/UX apparaît vraiment dans le PDF
    }),
    ("tests_cv/cv3_bi.pdf", {
        "Excel", "SQL", "Power BI", "Data Analysis", "Anglais"
    }),
    ("tests_cv/cv4_finance.pdf", {
        "Comptabilité", "Fiscalité", "Analyse financière", "Excel", "SAP", "Anglais"
    }),
]

precisions, rappels, f1s = [], [], []

for chemin, verite in tests:
    fichier = Path(chemin)
    texte = anonymiser(lire_cv(fichier.name, fichier.read_bytes()))
    predites = set(extraire_competences(texte))

    tp = len(predites & verite)
    fp = len(predites - verite)
    fn = len(verite - predites)

    p = tp / (tp + fp) if (tp + fp) else 0
    r = tp / (tp + fn) if (tp + fn) else 0
    f1 = 2 * p * r / (p + r) if (p + r) else 0

    precisions.append(p)
    rappels.append(r)
    f1s.append(f1)

    print(f"{fichier.name} -> TP={tp}, FP={fp}, FN={fn} | P={p:.2f}, R={r:.2f}, F1={f1:.2f}")
    if fp:
        print("   Faux positifs :", predites - verite)
    if fn:
        print("   Faux négatifs :", verite - predites)

print(f"\nMOYENNE -> P={sum(precisions)/len(tests):.2f}, R={sum(rappels)/len(tests):.2f}, F1={sum(f1s)/len(tests):.2f}")