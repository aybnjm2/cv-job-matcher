# CV Job Matcher

Une application web en français qui analyse un CV au format PDF ou DOCX, extrait le profil du candidat, puis le compare à un catalogue d'offres d'emploi et de stages.

## Fonctionnalités

- Analyse locale des CV PDF et DOCX, avec prise en charge du maximum 5 Mo.
- Détection des compétences, des années d'expérience et du niveau d'études.
- Anonymisation automatique des adresses e-mail, liens et numéros de téléphone marocains.
- Classement des offres par score d'adéquation pour les emplois et les stages.
- Filtrage par domaine d'activité.
- Comparaison hybride basée sur :
  - les embeddings multilingues `intfloat/multilingual-e5-small`;
  - la similarité TF-IDF;
  - la couverture des compétences;
  - l'expérience et le niveau d'études.
- Statistiques sur les compétences les plus demandées.
- Visualisation de la tokenisation spaCy et du modèle E5.
- Conseils personnalisés et plan d'apprentissage en français.
- Fonctionnement hors ligne pour les conseils avec un générateur local intégré; l'API Anthropic est facultative.

## Aperçu du fonctionnement

1. L'utilisateur téléverse un CV PDF ou DOCX.
2. spaCy extrait les compétences et les informations structurées du CV.
3. Le serveur calcule un score pour chaque offre sélectionnée.
4. Les offres sont classées en catégories « compatible », « accessible » ou « éloignée ».
5. L'utilisateur peut demander des conseils ou obtenir un plan de progression.

Les offres et compétences présentées dans l'interface sont chargées depuis les fichiers JSON du dossier `data/`.

## Prérequis

- Python 3.10 ou une version ultérieure
- `pip` et `venv`
- Une connexion Internet lors du premier lancement pour télécharger les modèles NLP

## Installation

Depuis Windows PowerShell :

```powershell
git clone https://github.com/aybnjm2/cv-job-matcher.git
cd cv-job-matcher

py -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m spacy download fr_core_news_md
```

Sous macOS ou Linux :

```bash
git clone https://github.com/aybnjm2/cv-job-matcher.git
cd cv-job-matcher

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m spacy download fr_core_news_md
```

Au premier chargement du module de matching, `SentenceTransformer` télécharge automatiquement le modèle `intfloat/multilingual-e5-small`.

## Configuration facultative

Le projet produit des conseils et des plans sans clé API. Pour utiliser les réponses générées par Anthropic à la place du générateur local, définissez `ANTHROPIC_API_KEY` :

Windows PowerShell :

```powershell
$env:ANTHROPIC_API_KEY = "votre-cle"
```

macOS/Linux :

```bash
export ANTHROPIC_API_KEY="votre-cle"
```

Ne commitez jamais cette clé dans le dépôt.

## Utilisation

Démarrez le serveur depuis la racine du projet :

```bash
python app.py
```

Puis ouvrez [http://127.0.0.1:5000](http://127.0.0.1:5000).

Dans l'interface :

1. Sélectionnez un CV PDF ou DOCX.
2. Choisissez emploi ou stage.
3. Limitez éventuellement la recherche à un domaine.
4. Corrigez les années d'expérience ou le niveau d'études si nécessaire.
5. Lancez l'analyse.
6. Consultez les offres, les statistiques de compétences et la tokenisation.
7. Demandez des conseils ou créez un plan d'apprentissage pour une offre donnée.

## API locale

L'application expose les endpoints suivants :

- `GET /` : interface web.
- `POST /api/analyser` : analyse un champ multipart nommé `cv` avec les champs facultatifs `experience`, `formation`, `type` et `domaine`.
- `POST /api/conseils` : reçoit l'identifiant d'une offre, le profil du candidat et l'action `conseils` ou `plan`.

## Structure du projet

```text
app.py                 Application Flask et routes HTTP
nlp/
  extraction.py        Lecture des CV, anonymisation et extraction NLP
  matching.py          Similarités et classement des offres
  statistiques.py      Agrégation des compétences demandées
  conseils.py          Conseils locaux ou générés avec Anthropic
data/
  offres.json          Catalogue des offres et stages
  competences.json     Référentiel des compétences et variantes
  formations.json      Ressources de formation
  projets.json         Suggestions de mini-projets
templates/
static/
```

## Données et confidentialité

Le texte du CV est anonymisé avant d'être retourné à l'interface ou utilisé pour les données d'analyse. L'application masque les adresses e-mail, liens et numéros de téléphone détectés. Le contenu brut du CV n'est pas envoyé à Anthropic : seules les données structurées du profil, les informations de l'offre et les compétences manquantes sont utilisées lorsqu'une génération LLM est activée.

## Dépannage

Si le modèle spaCy est introuvable :

```bash
python -m spacy download fr_core_news_md
```

Si le port `5000` est occupé, changez temporairement le port avec une modification locale de l'appel `app.run()` dans `app.py`, puis redémarrez le serveur.

Pour les formats PDF, seuls les PDF contenant du texte exploitable sont pris en charge. Les CV entièrement scannés doivent être exportés vers un PDF avec une couche texte ou convertis en DOCX.

## Aide

- Consultez les [issues GitHub](https://github.com/aybnjm2/cv-job-matcher/issues) pour signaler un bug ou demander une fonctionnalité.
- Utilisez les sections de ce README pour vérifier l'installation et les prérequis.

## Mainteneur et contributions

Le projet est maintenu par [AYB](https://github.com/aybnjm2).

Les contributions sont les bienvenues :

1. Forkez le dépôt.
2. Créez une branche dédiée.
3. Ajoutez ou mettez à jour les tests pertinents.
4. Vérifiez que l'application démarre sans erreur.
5. Ouvrez une Pull Request avec une description claire du changement.