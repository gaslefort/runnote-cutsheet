"""Point d'entrée de l'application RunNote & CutSheet."""
import os

from flask import Flask, render_template

import db
from routes.export import bp as export_bp
from routes.main import bp as main_bp
from routes.markers import bp as markers_bp
from routes.notes import bp as notes_bp
from routes.runs import bp as runs_bp


def create_app(test_config=None):
    """Crée et configure l'application Flask.

    On utilise une fonction (patron « application factory ») pour pouvoir
    créer une application différente pendant les tests, avec sa propre base.
    """
    app = Flask(__name__, instance_relative_config=True)

    # Configuration par défaut.
    # La clé secrète doit venir d'une variable d'environnement en déploiement.
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "cle-de-developpement-a-changer"),
        DATABASE=os.path.join(app.instance_path, "runnote.db"),
    )
    if test_config is not None:
        app.config.update(test_config)

    # Le dossier « instance » contient le fichier de la base SQLite
    os.makedirs(app.instance_path, exist_ok=True)

    # Base de données : fermeture automatique + création des tables au démarrage
    db.init_app(app)
    with app.app_context():
        db.init_db()

    # Groupes de routes (un « blueprint » par module)
    app.register_blueprint(main_bp)
    app.register_blueprint(notes_bp)
    app.register_blueprint(runs_bp)
    app.register_blueprint(markers_bp)
    app.register_blueprint(export_bp)

    # Pages d'erreur claires
    @app.errorhandler(404)
    def page_introuvable(erreur):
        return render_template(
            "error.html", code=404, message="Page introuvable."), 404

    @app.errorhandler(500)
    def erreur_interne(erreur):
        return render_template(
            "error.html", code=500,
            message="Une erreur interne est survenue. Réessaie plus tard."), 500

    return app


if __name__ == "__main__":
    create_app().run()
