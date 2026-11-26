"""Routes générales : page d'accueil (couche « contrôleur »)."""
from flask import Blueprint, render_template

from db import get_db

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    """Page d'accueil : affiche le nombre d'éléments de chaque module."""
    base = get_db()
    stats = {
        "notes": base.execute("SELECT COUNT(*) FROM route_notes").fetchone()[0],
        "runs": base.execute("SELECT COUNT(*) FROM runs").fetchone()[0],
        "markers": base.execute("SELECT COUNT(*) FROM markers").fetchone()[0],
    }
    return render_template("index.html", stats=stats)
