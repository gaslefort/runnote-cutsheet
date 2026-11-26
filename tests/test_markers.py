"""Tests du module EditMarkers (marqueurs de montage, tri, statuts, filtres)."""
import re


def test_liste_marqueurs_vide(client):
    reponse = client.get("/markers")
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Marqueurs de montage" in texte
    assert "Aucun marqueur de montage pour le moment" in texte


def test_creer_marqueur_valide_statut_par_defaut_et_compteur(client, conn):  # EM-01, RG-05
    # Vérifie que le formulaire propose "A_FAIRE" par défaut
    formulaire = client.get("/markers/new").get_data(as_text=True)
    assert re.search(r'<option value="A_FAIRE"\s+selected>', formulaire)

    reponse = client.post(
        "/markers/new",
        data={
            "video_project": "Vidéo Any% Novembre",
            "run_id": "",
            "timecode": "02:15.500",
            "marker_type": "CLIP",
            "description": "Moment drôle sur le saut",
        },
        follow_redirects=True,
    )
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Marqueur de montage créé avec succès." in texte
    assert "Vidéo Any% Novembre" in texte
    assert "02:15.500" in texte

    ligne = conn.execute("SELECT * FROM markers").fetchone()
    assert ligne["timecode_ms"] == 135_500
    assert ligne["run_id"] is None
    assert ligne["status"] == "A_FAIRE"

    accueil = client.get("/").get_data(as_text=True)
    assert '<p class="display-6 mb-2">1</p>' in accueil


def test_marqueur_rattache_a_run_reste_si_run_supprimee(client, conn):  # EM-01, RG-06
    client.post(
        "/runs/new",
        data={"run_date": "2026-11-26", "category": "Any%", "time": "12:00", "status": "PB"},
    )
    run_id = conn.execute("SELECT id FROM runs").fetchone()["id"]

    client.post(
        "/markers/new",
        data={
            "video_project": "Montage PB",
            "run_id": str(run_id),
            "timecode": "05:10",
            "marker_type": "EFFET",
            "status": "A_FAIRE",
            "description": "Zoom sur le boss",
        },
    )

    liste = client.get("/markers").get_data(as_text=True)
    assert "2026-11-26 — Any% (12:00)" in liste

    # Suppression de la run : le marqueur doit rester, avec run_id = None
    client.post(f"/runs/{run_id}/delete")
    ligne = conn.execute("SELECT run_id, description FROM markers").fetchone()
    assert ligne is not None
    assert ligne["run_id"] is None
    assert ligne["description"] == "Zoom sur le boss"


def test_creer_marqueur_invalide_refuse_et_conserve_saisies(client, conn):  # RG-05, RG-06, RG-07
    reponse = client.post(
        "/markers/new",
        data={
            "video_project": "   ",
            "run_id": "999",
            "timecode": "12:99",
            "marker_type": "INCONNU",
            "status": "BIDON",
            "description": "Description conservée",
        },
    )
    assert reponse.status_code == 400
    texte = reponse.get_data(as_text=True)
    assert "projet vidéo" in texte.lower()
    assert "run sélectionnée" in texte.lower()
    assert "timecode" in texte.lower()
    assert "type de marqueur" in texte.lower()
    assert "statut" in texte.lower()
    assert "Description conservée" in texte
    assert conn.execute("SELECT COUNT(*) FROM markers").fetchone()[0] == 0


def test_marqueurs_tries_par_timecode(client):  # EM-02
    for tc in ("10:00", "01:30", "05:45"):
        client.post(
            "/markers/new",
            data={
                "video_project": "Projet Tri",
                "timecode": tc,
                "marker_type": "TRANSITION",
                "status": "A_FAIRE",
            },
        )
    texte = client.get("/markers?project=Projet+Tri").get_data(as_text=True)
    assert texte.index("01:30") < texte.index("05:45") < texte.index("10:00")


def test_modifier_marqueur(client, conn):  # EM-03
    client.post(
        "/markers/new",
        data={
            "video_project": "Vidéo 1",
            "timecode": "01:00",
            "marker_type": "CLIP",
            "status": "A_FAIRE",
            "description": "Avant",
        },
    )
    marker_id = conn.execute("SELECT id FROM markers").fetchone()["id"]

    reponse = client.post(
        f"/markers/{marker_id}/edit",
        data={
            "video_project": "Vidéo 2",
            "run_id": "",
            "timecode": "03:20",
            "marker_type": "VOIX_OFF",
            "status": "EN_COURS",
            "description": "Après",
        },
        follow_redirects=True,
    )
    assert reponse.status_code == 200
    assert "Marqueur modifié avec succès." in reponse.get_data(as_text=True)

    ligne = conn.execute("SELECT * FROM markers WHERE id = ?", (marker_id,)).fetchone()
    assert ligne["video_project"] == "Vidéo 2"
    assert ligne["timecode_ms"] == 200_000
    assert ligne["marker_type"] == "VOIX_OFF"
    assert ligne["status"] == "EN_COURS"
    assert client.get("/markers/999/edit").status_code == 404


def test_changement_rapide_statut_marqueur(client, conn):  # EM-05
    client.post(
        "/markers/new",
        data={
            "video_project": "Vidéo Statut",
            "timecode": "00:30",
            "marker_type": "CLIP",
            "status": "A_FAIRE",
        },
    )
    marker_id = conn.execute("SELECT id FROM markers").fetchone()["id"]

    reponse = client.post(
        f"/markers/{marker_id}/status",
        data={"status": "FAIT"},
        follow_redirects=True,
    )
    assert reponse.status_code == 200
    assert "Statut mis à jour : Fait." in reponse.get_data(as_text=True)

    ligne = conn.execute("SELECT status FROM markers WHERE id = ?", (marker_id,)).fetchone()
    assert ligne["status"] == "FAIT"

    # Statut invalide refusé sans casser la donnée
    invalide = client.post(
        f"/markers/{marker_id}/status",
        data={"status": "BIDON"},
        follow_redirects=True,
    )
    assert "Le statut demandé est invalide." in invalide.get_data(as_text=True)
    statut_actuel = conn.execute(
        "SELECT status FROM markers WHERE id = ?", (marker_id,)
    ).fetchone()["status"]
    assert statut_actuel == "FAIT"


def test_supprimer_marqueur_en_post_et_refus_en_get(client, conn):  # EM-04, RG-08
    client.post(
        "/markers/new",
        data={
            "video_project": "Vidéo Suppr",
            "timecode": "00:15",
            "marker_type": "CLIP",
            "status": "A_FAIRE",
        },
    )
    marker_id = conn.execute("SELECT id FROM markers").fetchone()["id"]

    assert client.get(f"/markers/{marker_id}/delete").status_code == 405

    reponse = client.post(f"/markers/{marker_id}/delete", follow_redirects=True)
    assert reponse.status_code == 200
    assert "Marqueur supprimé." in reponse.get_data(as_text=True)
    assert conn.execute("SELECT COUNT(*) FROM markers").fetchone()[0] == 0
    assert client.post("/markers/999/delete").status_code == 404


def test_filtrer_marqueurs_par_projet_statut_et_type(client):  # EM-06
    client.post(
        "/markers/new",
        data={
            "video_project": "Projet A",
            "timecode": "01:00",
            "marker_type": "CLIP",
            "status": "A_FAIRE",
            "description": "Desc M1",
        },
    )
    client.post(
        "/markers/new",
        data={
            "video_project": "Projet A",
            "timecode": "02:00",
            "marker_type": "VOIX_OFF",
            "status": "FAIT",
            "description": "Desc M2",
        },
    )
    client.post(
        "/markers/new",
        data={
            "video_project": "Projet B",
            "timecode": "03:00",
            "marker_type": "CLIP",
            "status": "FAIT",
            "description": "Desc M3",
        },
    )

    par_projet = client.get("/markers?project=Projet+A").get_data(as_text=True)
    assert "Desc M1" in par_projet
    assert "Desc M2" in par_projet
    assert "Desc M3" not in par_projet

    par_statut = client.get("/markers?status=FAIT").get_data(as_text=True)
    assert "Desc M2" in par_statut
    assert "Desc M3" in par_statut
    assert "Desc M1" not in par_statut

    combine = client.get(
        "/markers?project=Projet+A&type=VOIX_OFF&status=FAIT"
    ).get_data(as_text=True)
    assert "Desc M2" in combine
    assert "Desc M1" not in combine
    assert "Desc M3" not in combine


def test_echappement_xss_et_menu_marqueurs_actif(client):  # GN-01
    client.post(
        "/markers/new",
        data={
            "video_project": "<script>alert(1)</script>",
            "timecode": "00:10",
            "marker_type": "CLIP",
            "status": "A_FAIRE",
            "description": "<b>Test</b>",
        },
    )
    texte = client.get("/markers").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in texte
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in texte
    assert "&lt;b&gt;Test&lt;/b&gt;" in texte

    accueil = client.get("/").get_data(as_text=True)
    assert 'href="/markers"' in accueil
