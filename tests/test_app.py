"""Tests de l'application : pages principales, erreurs, performance et démo."""
import time

from seed_demo import seed_database


def test_page_accueil_repond(client):
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "RunNote" in reponse.get_data(as_text=True)


def test_accueil_affiche_les_trois_modules(client):
    texte = client.get("/").get_data(as_text=True)
    assert "Fiches de route" in texte
    assert "Runs" in texte
    assert "Marqueurs de montage" in texte


def test_page_inconnue_renvoie_404(client):
    reponse = client.get("/cette-page-n-existe-pas")
    assert reponse.status_code == 404
    assert "Page introuvable" in reponse.get_data(as_text=True)


def test_erreur_interne_renvoie_500(app):
    @app.route("/provoquer-erreur-500")
    def route_cassee():
        raise RuntimeError("Erreur de test")

    app.config["PROPAGATE_EXCEPTIONS"] = False
    reponse = app.test_client().get("/provoquer-erreur-500")
    assert reponse.status_code == 500
    assert "Une erreur interne est survenue" in reponse.get_data(as_text=True)


def test_performance_avec_1000_enregistrements(client, conn):
    fiches = [
        (f"Fiche route {i}", "Any%", f"Contenu détaillé de la fiche numéro {i}")
        for i in range(1000)
    ]
    conn.executemany(
        "INSERT INTO route_notes (title, category, content) VALUES (?, ?, ?)",
        fiches,
    )
    conn.commit()

    debut_liste = time.perf_counter()
    rep_liste = client.get("/notes")
    duree_liste = time.perf_counter() - debut_liste
    assert rep_liste.status_code == 200
    assert duree_liste < 1.0

    debut_recherche = time.perf_counter()
    rep_recherche = client.get("/notes?q=numero+500")
    duree_recherche = time.perf_counter() - debut_recherche
    assert rep_recherche.status_code == 200
    assert duree_recherche < 1.0


def test_seed_demo_remplit_base_et_respecte_donnees_existantes(app, conn):
    # Base vide -> insertion effectuée
    assert seed_database(app) is True
    assert conn.execute("SELECT COUNT(*) FROM route_notes").fetchone()[0] == 4
    assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 6
    assert conn.execute("SELECT COUNT(*) FROM markers").fetchone()[0] == 5

    # Base déjà remplie sans --reset -> ne duplique pas
    assert seed_database(app, reset=False) is False
    assert conn.execute("SELECT COUNT(*) FROM route_notes").fetchone()[0] == 4

    # Avec reset=True -> réinitialise proprement
    assert seed_database(app, reset=True) is True
    assert conn.execute("SELECT COUNT(*) FROM route_notes").fetchone()[0] == 4
