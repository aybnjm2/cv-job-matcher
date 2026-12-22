"""Génération de conseils personnalisés, avec ou sans LLM."""
import json
import os

MODELE_LLM = "claude-haiku-5-5"

CONSIGNE = """Tu es un conseiller en orientation bienveillant qui s'adresse directement au candidat (vouvoiement).
Rédige une réponse naturelle en français, en 3 courts paragraphes, sans titres ni listes, 200 mots maximum :
1. les points forts du candidat pour ce poste ;
2. la compétence à apprendre en premier, pourquoi elle compte pour ce poste, puis les suivantes ;
3. un petit projet pratique concret et un encouragement sobre.
Utilise uniquement les données et les formations fournies. N'invente ni cours, ni lien, ni compétence.
Si l'expérience est insuffisante, conseille un stage ou des projets personnels.

Exemple de ton et de style :
"Votre maîtrise de SQL est un bon point de départ pour ce poste. Pour aller plus loin, je vous conseille de commencer par Power BI, car vous devrez présenter vos analyses sous forme de tableaux de bord."
"""


def formations_pour(competences):
    with open("data/formations.json", encoding="utf-8") as f:
        formations = json.load(f)
    return {c: formations.get(c, []) for c in competences}


def construire_donnees(profil, resultat):
    """Seules des données structurées sont envoyées, jamais le CV brut."""
    offre = resultat["offre"]
    demandees = offre["competences_obligatoires"] + offre["competences_souhaitees"]
    return {
        "poste": offre["titre"],
        "mission": offre["description"],
        "points_forts": [c for c in demandees if c in profil["competences"]],
        # Les compétences obligatoires viennent en premier
        "competences_manquantes": resultat["manquantes"],
        "competences_obligatoires": offre["competences_obligatoires"],
        "experience_candidat": profil["experience"],
        "experience_demandee": offre["experience_min_annees"],
        "formations_disponibles": formations_pour(resultat["manquantes"]),
    }


def enumerer(mots):
    """['A', 'B', 'C'] devient 'A, B et C'."""
    if len(mots) < 2:
        return "".join(mots)
    return ", ".join(mots[:-1]) + " et " + mots[-1]


def rediger_sans_llm(d):
    """Texte rédigé à partir d'un modèle de phrases, sans clé API."""
    paragraphes = []
    if d["points_forts"]:
        paragraphes.append(f"Pour le poste « {d['poste']} », vous pouvez déjà vous appuyer sur "
                           f"vos compétences en {enumerer(d['points_forts'])}.")
    else:
        paragraphes.append(f"Le poste « {d['poste']} » demande des compétences qui n'apparaissent "
                           "pas encore dans votre CV, mais vous pouvez les acquérir progressivement.")

    manquantes = d["competences_manquantes"]
    if manquantes:
        premiere = manquantes[0]
        cours = d["formations_disponibles"][premiere]
        phrase = f"Je vous conseille de commencer par {premiere}"
        if cours:
            phrase += f", par exemple avec la formation suivante : {cours[0]}"
        phrase += "."
        if manquantes[1:]:
            phrase += f" Vous pourrez ensuite progresser en {enumerer(manquantes[1:])}."
        phrase += f" Un petit projet personnel utilisant {premiere} vous permettra de le montrer sur votre CV."
        paragraphes.append(phrase)

    if d["experience_candidat"] < d["experience_demandee"]:
        paragraphes.append(f"L'offre demande {d['experience_demandee']} an(s) d'expérience. "
                           "Un stage ou des projets concrets vous aideront à vous en rapprocher.")
    return "\n\n".join(paragraphes)


def generer_conseils(profil, resultat):
    donnees = construire_donnees(profil, resultat)

    if not os.getenv("ANTHROPIC_API_KEY"):
        return rediger_sans_llm(donnees)

    import anthropic

    client = anthropic.Anthropic()
    reponse = client.messages.create(
        model=MODELE_LLM,
        max_tokens=1500,
        system=CONSIGNE,
        messages=[{"role": "user", "content": json.dumps(donnees, ensure_ascii=False)}],
    )
    # La consommation de tokens s'affiche dans le terminal
    print("Tokens :", reponse.usage.input_tokens, "entrée,", reponse.usage.output_tokens, "sortie")
    return "".join(bloc.text for bloc in reponse.content if bloc.type == "text")


CONSIGNE_PLAN = """Tu es un conseiller en formation. Rédige en français un plan d'apprentissage en vouvoyant le candidat.
Une étape par compétence manquante, dans l'ordre fourni, avec pour chacune : les semaines,
l'objectif, la formation (uniquement parmi celles fournies) et un mini-projet.
Sois concret et concis. N'invente ni cours, ni lien."""


def generer_plan(profil, resultat, semaines_par_etape=2):
    """Construit un programme : une étape et un mini-projet par compétence manquante."""
    donnees = construire_donnees(profil, resultat)
    manquantes = donnees["competences_manquantes"]
    if not manquantes:
        return "Aucune compétence ne vous manque pour cette offre."

    with open("data/projets.json", encoding="utf-8") as f:
        projets = json.load(f)
    etapes = []
    for i, competence in enumerate(manquantes):
        debut = i * semaines_par_etape + 1
        fin = debut + semaines_par_etape - 1
        etapes.append({"semaines": f"{debut} à {fin}" if fin > debut else str(debut),
                       "competence": competence,
                       "formations": donnees["formations_disponibles"][competence],
                       "mini_projet": projets[competence]})

    if not os.getenv("ANTHROPIC_API_KEY"):
        return "\n\n".join(
            f"#### Semaine(s) {e['semaines']} : {e['competence']}\n"
            f"Suivez {enumerer(e['formations'])}.\n\n"
            f"**Mini-projet :** {e['mini_projet']}."
            for e in etapes)

    import anthropic

    reponse = anthropic.Anthropic().messages.create(
        model=MODELE_LLM,
        max_tokens=3000,
        system=CONSIGNE_PLAN,
        messages=[{"role": "user", "content": json.dumps(
            {"poste": donnees["poste"], "etapes": etapes}, ensure_ascii=False)}],
    )
    return "".join(bloc.text for bloc in reponse.content if bloc.type == "text")