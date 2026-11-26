"""Éléments partagés par tous les tests (appelés « fixtures » dans pytest)."""
import pytest

from app import create_app
from db import get_db


@pytest.fixture
def app(tmp_path):
    """Une application de test, avec sa propre base temporaire (jetée après le test)."""
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})


@pytest.fixture
def client(app):
    """Un « faux navigateur » pour interroger l'application sans lancer de serveur."""
    return app.test_client()


@pytest.fixture
def conn(app):
    """Une connexion directe à la base de test, pour vérifier le schéma SQL."""
    with app.app_context():
        yield get_db()
