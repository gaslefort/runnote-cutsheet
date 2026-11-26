"""Accès à la base de données SQLite (couche « modèle » de l'architecture).

Ce module est le seul à ouvrir et fermer la connexion à la base.
"""
import sqlite3

from flask import current_app, g


def get_db():
    """Retourne la connexion à la base pour la requête en cours.

    La connexion est créée à la première demande, puis réutilisée jusqu'à la
    fin de la requête (elle est rangée dans l'objet spécial « g » de Flask).
    """
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        # Permet d'écrire ligne["title"] au lieu de ligne[1]
        g.db.row_factory = sqlite3.Row
        # SQLite n'applique les clés étrangères que si on le demande
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    """Ferme la connexion à la fin de la requête."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Crée les tables si elles n'existent pas, d'après le fichier schema.sql."""
    db = get_db()
    with current_app.open_resource("schema.sql") as fichier:
        db.executescript(fichier.read().decode("utf-8"))


def init_app(app):
    """Demande à Flask de fermer la connexion automatiquement après chaque requête."""
    app.teardown_appcontext(close_db)
