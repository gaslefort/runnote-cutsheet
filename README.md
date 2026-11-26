# RunNote & CutSheet

Application web légère de productivité pour **speedrunners** et **créateurs de contenu / monteurs vidéo** :
elle regroupe au même endroit les notes de route, le journal de runs et les marqueurs de montage.

Projet individuel, L2-CS, ISI (Université Tunis El Manar), année universitaire 2026/2027.

## Fonctionnalités prévues

| Module | Contenu | État |
|---|---|---|
| Socle | Structure Flask, base SQLite, page d'accueil, tests du schéma | Terminé |
| RouteNotes | Fiches de route : créer, consulter, modifier, supprimer, tags, recherche | À faire |
| SessionRuns | Journal de runs et statistiques | À faire |
| EditMarkers | Marqueurs de montage avec statut | À faire |
| Export | Export JSON / Markdown | À faire |

## Technologies

Python 3, Flask, SQLite (module `sqlite3`), HTML/CSS avec Bootstrap 5, pytest.

## Installation

Prérequis : Python 3.9 ou plus récent.

```bash
# 1. Créer l'environnement virtuel
python -m venv venv

# 2. L'activer
#    Windows (PowerShell) :  venv\Scripts\Activate.ps1
#    Windows (cmd)        :  venv\Scripts\activate.bat
#    macOS / Linux        :  source venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt
```

## Lancer l'application

```bash
flask --app app run --debug
```

Ouvrir ensuite http://127.0.0.1:5000 dans un navigateur.
La base de données (`instance/runnote.db`) est créée automatiquement au premier lancement.

## Lancer les tests

```bash
pytest
```

## Organisation du code

```
runnote-cutsheet/
|-- app.py              crée et configure l'application Flask
|-- db.py               connexion à SQLite et création des tables
|-- schema.sql          définition des tables de la base
|-- routes/             routes de chaque module (une par module)
|-- templates/          pages HTML (Jinja2)
|-- static/             fichiers CSS
|-- tests/              tests automatisés (pytest)
|-- requirements.txt    dépendances Python
`-- README.md
```

## Configuration

La clé secrète de Flask est lue dans la variable d'environnement `SECRET_KEY`.
En local, une valeur de développement est utilisée par défaut ; elle doit être
remplacée lors d'un déploiement en ligne.
