"""Tests du module SessionRuns (journal de runs, statistiques et filtres)."""
from datetime import date


def test_liste_runs_vide(client):
    reponse = client.get("/runs")
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Journal de runs" in texte
    assert "Aucune run enregistrée pour le moment" in texte


def test_formulaire_creation_propose_date_du_jour(client):  # RG-03
    texte = client.get("/runs/new").get_data(as_text=True)
    assert date.today().isoformat() in texte


def test_creer_run_valide(client, conn):  # SR-01
    reponse = client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-26",
            "category": "Any%",
            "time": "12:34.500",
            "status": "PB",
            "notes": "Très bon split au chapitre 2.",
        },
        follow_redirects=True,
    )
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Run enregistrée avec succès." in texte
    assert "Any%" in texte
    assert "12:34.500" in texte

    ligne = conn.execute("SELECT * FROM runs").fetchone()
    assert ligne["time_ms"] == 754_500
    assert ligne["status"] == "PB"

    accueil = client.get("/").get_data(as_text=True)
    assert '<p class="display-6 mb-2">1</p>' in accueil


def test_creer_run_invalide_refuse_et_conserve_saisies(client, conn):  # RG-02, RG-03, RG-09
    reponse = client.post(
        "/runs/new",
        data={
            "run_date": "2026-02-30",
            "category": "   ",
            "time": "-05:00",
            "status": "BIDON",
            "notes": "Notes conservées",
        },
    )
    assert reponse.status_code == 400
    texte = reponse.get_data(as_text=True)
    assert "date" in texte.lower()
    assert "catégorie" in texte.lower()
    assert "temps" in texte.lower()
    assert "statut" in texte.lower()
    assert "Notes conservées" in texte
    assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0


def test_liste_runs_triee_plus_recente_en_premier(client):  # SR-02
    client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-20",
            "category": "Any%",
            "time": "15:00",
            "status": "A_ANALYSER",
        },
    )
    client.post(
        "/runs/new",
        data={"run_date": "2026-11-26", "category": "Any%", "time": "12:00", "status": "PB"},
    )
    texte = client.get("/runs").get_data(as_text=True)
    assert texte.index("2026-11-26") < texte.index("2026-11-20")


def test_modifier_run(client, conn):  # SR-03
    client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-25",
            "category": "Any%",
            "time": "14:00",
            "status": "A_ANALYSER",
        },
    )
    run_id = conn.execute("SELECT id FROM runs").fetchone()["id"]

    reponse = client.post(
        f"/runs/{run_id}/edit",
        data={
            "run_date": "2026-11-26",
            "category": "100%",
            "time": "1:02:03",
            "status": "PB",
            "notes": "Temps corrigé",
        },
        follow_redirects=True,
    )
    assert reponse.status_code == 200
    assert "Run modifiée avec succès." in reponse.get_data(as_text=True)

    ligne = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    assert ligne["category"] == "100%"
    assert ligne["time_ms"] == 3_723_000
    assert ligne["status"] == "PB"
    assert client.get("/runs/999/edit").status_code == 404


def test_supprimer_run_en_post_et_refus_en_get(client, conn):  # SR-04, RG-08
    client.post(
        "/runs/new",
        data={"run_date": "2026-11-26", "category": "Any%", "time": "10:00", "status": "RESET"},
    )
    run_id = conn.execute("SELECT id FROM runs").fetchone()["id"]

    assert client.get(f"/runs/{run_id}/delete").status_code == 405

    reponse = client.post(f"/runs/{run_id}/delete", follow_redirects=True)
    assert reponse.status_code == 200
    assert "Run supprimée." in reponse.get_data(as_text=True)
    assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0
    assert client.post("/runs/999/delete").status_code == 404


def test_statistiques_meilleur_temps_hors_reset_et_repartition(client):  # SR-05, RG-04
    # Une run RESET plus rapide (05:00) ne doit PAS compter comme meilleur temps
    client.post(
        "/runs/new",
        data={"run_date": "2026-11-24", "category": "Any%", "time": "05:00", "status": "RESET"},
    )
    client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-25",
            "category": "Any%",
            "time": "12:30",
            "status": "A_ANALYSER",
        },
    )
    client.post(
        "/runs/new",
        data={"run_date": "2026-11-26", "category": "Any%", "time": "11:45", "status": "PB"},
    )
    client.post(
        "/runs/new",
        data={"run_date": "2026-11-26", "category": "100%", "time": "45:10", "status": "PB"},
    )

    texte = client.get("/runs").get_data(as_text=True)
    # Total = 4 ; PB = 2 (50 %), Reset = 1 (25 %), À analyser = 1 (25 %)
    assert "2 (50 %)" in texte
    assert "1 (25 %)" in texte
    # Meilleur temps Any% = 11:45 (pas 05:00), 100% = 45:10
    assert '<span class="badge text-bg-success fs-6">11:45</span>' in texte
    assert '<span class="badge text-bg-success fs-6">45:10</span>' in texte
    assert '<span class="badge text-bg-success fs-6">05:00</span>' not in texte


def test_filtrer_runs_par_statut_et_categorie(client):  # SR-06
    client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-25",
            "category": "Any%",
            "time": "11:00",
            "status": "PB",
            "notes": "Run A",
        },
    )
    client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-25",
            "category": "Any%",
            "time": "04:00",
            "status": "RESET",
            "notes": "Run B",
        },
    )
    client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-26",
            "category": "100%",
            "time": "40:00",
            "status": "PB",
            "notes": "Run C",
        },
    )

    par_statut = client.get("/runs?status=RESET").get_data(as_text=True)
    assert "Run B" in par_statut
    assert "Run A" not in par_statut
    assert "Run C" not in par_statut

    par_cat = client.get("/runs?category=100%25").get_data(as_text=True)
    assert "Run C" in par_cat
    assert "Run A" not in par_cat

    combine = client.get("/runs?status=PB&category=Any%25").get_data(as_text=True)
    assert "Run A" in combine
    assert "Run B" not in combine
    assert "Run C" not in combine


def test_echappement_xss_et_menu_runs_actif(client):  # GN-01
    client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-26",
            "category": "<script>alert(1)</script>",
            "time": "10:00",
            "status": "PB",
            "notes": "<img src=x onerror=alert(2)>",
        },
    )
    texte = client.get("/runs").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in texte
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in texte
    assert "&lt;img src=x onerror=alert(2)&gt;" in texte

    accueil = client.get("/").get_data(as_text=True)
    assert 'href="/runs"' in accueil
