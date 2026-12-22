"""Serveur web. Lancer avec : python app.py, puis ouvrir http://127.0.0.1:5000"""
import json

from flask import Flask, jsonify, render_template, request

from nlp.conseils import generer_conseils, generer_plan
from nlp.extraction import analyser_cv, anonymiser, extraire_entites, lire_cv, nlp
from nlp.matching import charger_offres, classer_offres, filtrer_offres, modele
from nlp.statistiques import competences_demandees

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 Mo


@app.get("/")
def accueil():
    domaines = sorted({o["domaine"] for o in charger_offres()})
    return render_template("index.html", domaines=domaines)


@app.post("/api/analyser")
def analyser():
    fichier = request.files.get("cv")
    if not fichier or not fichier.filename.lower().endswith((".pdf", ".docx")):
        return jsonify(erreur="Choisissez un CV au format PDF ou DOCX."), 400
    try:
        texte = anonymiser(lire_cv(fichier.filename, fichier.read()))
    except Exception:
        return jsonify(erreur="Ce fichier est illisible. Essayez de l'exporter à nouveau."), 400
    if not texte.strip():
        return jsonify(erreur="Aucun texte trouvé. Les CV scannés ne sont pas pris en charge."), 400

    profil = analyser_cv(texte)
    # Les corrections de l'utilisateur remplacent les valeurs détectées
    for cle in ("experience", "formation"):
        valeur = request.form.get(cle, "")
        if valeur.isdigit():
            profil[cle] = int(valeur)

    type_offre = request.form.get("type", "emploi")
    domaine = request.form.get("domaine", "Tous")
    extrait = texte[:400]
    return jsonify(
        profil=profil,
        offres=classer_offres(texte, profil, type_offre, domaine),
        statistiques=competences_demandees(filtrer_offres(type_offre, domaine), profil["competences"]),
        tokenisation={
            "extrait": extrait,
            "mots": [t.text for t in nlp(extrait) if not t.is_space],
            "lemmes": [t.lemma_ for t in nlp(extrait) if not t.is_space],
            "sous_mots": modele.tokenizer.tokenize(extrait),
            "total": len(modele.tokenizer.encode(texte, verbose=False)),
            "entites": extraire_entites(extrait),
        },
    )


@app.post("/api/conseils")
def conseils():
    demande = request.get_json()
    offre = next((o for o in charger_offres() if o["id"] == demande["id"]), None)
    if offre is None:
        return jsonify(erreur="Offre introuvable."), 404
    profil = demande["profil"]
    demandees = offre["competences_obligatoires"] + offre["competences_souhaitees"]
    resultat = {"offre": offre,
                "manquantes": [c for c in demandees if c not in profil["competences"]]}
    fonction = generer_plan if demande["action"] == "plan" else generer_conseils
    try:
        return jsonify(texte=fonction(profil, resultat))
    except Exception as erreur:
        app.logger.error(erreur)
        return jsonify(erreur="La génération a échoué. Vérifiez la clé API et la connexion."), 502


if __name__ == "__main__":
    app.run(debug=False)