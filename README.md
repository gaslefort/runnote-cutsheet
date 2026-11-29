# RunNote & CutSheet

Application web légère de productivité pour **speedrunners** et **créateurs de contenu / monteurs vidéo** :
elle regroupe au même endroit les notes de route, le journal de runs et les marqueurs de montage.

Projet individuel, L2-CS, ISI (Université Tunis El Manar), année universitaire 2026/2027.

- **Démonstration en ligne (PythonAnywhere)** : https://gaslefort.pythonanywhere.com (données fictives)

## Fonctionnalités réalisées

| Module | Contenu | État |
|---|---|---|
| Socle | Structure Flask, base SQLite, page d'accueil, gestion des erreurs (404/500) | Terminé |
| RouteNotes | Fiches de route : créer, consulter, modifier, supprimer avec confirmation, tags normalisés, recherche et filtres (`RN-01` à `RN-08`) | Terminé |
| SessionRuns | Journal de runs, statistiques (dont meilleur temps par catégorie hors `Reset`) et filtres (`SR-01` à `SR-06`) | Terminé |
| EditMarkers | Marqueurs de montage triés par timecode, lien facultatif vers une run, changement rapide de statut et filtres (`EM-01` à `EM-06`) | Terminé |
| Export | Export téléchargeable en JSON (fiches, marqueurs, runs) et en Markdown (`EX-01` à `EX-04`) | Terminé |

## Technologies

Python 3, Flask, SQLite (module standard `sqlite3` avec requêtes paramétrées, sans ORM),
Jinja2, HTML/CSS avec Bootstrap 5 (CDN), `pytest`.

## Installation

Prérequis : Python 3.9 ou plus récent.

```powershell
# 1. Créer l'environnement virtuel
python -m venv venv

# 2. L'activer
#    Windows (PowerShell) :  .\venv\Scripts\Activate.ps1
#    Windows (cmd)        :  venv\Scripts\activate.bat
#    macOS / Linux        :  source venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt
```

## Données de démonstration (optionnel)

Pour remplir rapidement la base locale avec des données fictives réalistes (4 fiches de route, 6 runs, 5 marqueurs) :

```powershell
# Insère les données si la base est vide
python seed_demo.py

# Ou réinitialise puis insère les données de démonstration
python seed_demo.py --reset
```

## Lancer l'application

```powershell
flask --app app run --debug
```

Ouvrir ensuite `http://127.0.0.1:5000` dans un navigateur.
La base de données (`instance/runnote.db`) est créée automatiquement au premier lancement.

## Lancer les tests

```powershell
pytest -v
```

La suite comprend **79 tests automatisés** couvrant le schéma SQLite, les utilitaires de durée,
les 4 modules fonctionnels, les règles de gestion, la sécurité de base (XSS, requêtes paramétrées),
les pages d'erreur (`404`, `500`) et la performance avec 1 000 fiches.
Les scénarios détaillés sont documentés dans `TESTS_FONCTIONNELS.md`.

## Organisation du code

```text
runnote-cutsheet/
|-- app.py                  point d'entrée : création de l'app Flask, blueprints, pages 404/500
|-- db.py                   connexion SQLite (PRAGMA foreign_keys = ON) et création des tables
|-- schema.sql              définition des 5 tables SQLite et contraintes d'intégrité
|-- utils.py                conversion/formatage des durées (ms) et libellés des statuts/types
|-- seed_demo.py            script optionnel pour insérer un jeu de données fictives
|-- routes/                 contrôleurs Flask (un blueprint par module)
|   |-- main.py             page d'accueil (compteurs globaux)
|   |-- notes.py            module RouteNotes
|   |-- runs.py             module SessionRuns
|   |-- markers.py          module EditMarkers
|   `-- export.py           module Export (JSON et Markdown)
|-- templates/              pages HTML (Jinja2) organisées par module + base.html / error.html
|-- static/                 feuille de style CSS
|-- tests/                  tests automatisés pytest (test_app, test_schema, test_utils, test_notes, test_runs, test_markers, test_export)
|-- TESTS_FONCTIONNELS.md   scénarios de tests fonctionnels documentés
|-- pytest.ini              configuration pytest
|-- requirements.txt        dépendances Python
`-- README.md
```

## Configuration et déploiement

- La clé secrète de Flask est lue dans la variable d'environnement `SECRET_KEY`. En local, une valeur de développement est utilisée par défaut ; **elle doit être remplacée par une vraie clé secrète en déploiement**.
- **En production**, ne jamais lancer l'application avec `--debug` : utiliser un serveur WSGI (ex. `gunicorn` ou la configuration PythonAnywhere) avec le mode débogage désactivé.
- L'application est mono-utilisateur et sans authentification en v1 : toute démonstration en ligne doit uniquement utiliser des données fictives.
