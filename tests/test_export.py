"""Tests du module Export (téléchargements JSON et Markdown)."""
import json


def test_page_export_et_menu_actif(client):  # GN-01
    accueil = client.get("/").get_data(as_text=True)
    assert 'href="/export"' in accueil

    reponse = client.get("/export")
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Export des données" in texte
    assert "/export/notes.json" in texte
    assert "/export/markers.json" in texte
    assert "/export/cutsheet.md" in texte
    assert "/export/runs.json" in texte


def test_exports_json_base_vide(client):  # EX-01, EX-02, EX-04
    for url, nom_fichier in (
        ("/export/notes.json", "route_notes.json"),
        ("/export/markers.json", "edit_markers.json"),
        ("/export/runs.json", "session_runs.json"),
    ):
        reponse = client.get(url)
        assert reponse.status_code == 200
        assert f'filename="{nom_fichier}"' in reponse.headers["Content-Disposition"]
        assert "attachment" in reponse.headers["Content-Disposition"]
        assert json.loads(reponse.get_data(as_text=True)) == []


def test_export_notes_json_avec_tags(client):  # EX-01
    client.post(
        "/notes/new",
        data={
            "title": "Route Chapitre 1",
            "category": "Any%",
            "tags": "Craft, Boss",
            "content": "Prendre l'épée en fer.",
        },
    )

    reponse = client.get("/export/notes.json")
    assert reponse.status_code == 200
    data = json.loads(reponse.get_data(as_text=True))
    assert len(data) == 1
    assert data[0]["title"] == "Route Chapitre 1"
    assert data[0]["category"] == "Any%"
    assert data[0]["tags"] == ["boss", "craft"]
    assert data[0]["content"] == "Prendre l'épée en fer."


def test_export_markers_json(client, conn):  # EX-02
    client.post(
        "/runs/new",
        data={"run_date": "2026-11-26", "category": "Any%", "time": "12:30", "status": "PB"},
    )
    run_id = conn.execute("SELECT id FROM runs").fetchone()["id"]

    client.post(
        "/markers/new",
        data={
            "video_project": "Vidéo PB",
            "run_id": str(run_id),
            "timecode": "04:15",
            "marker_type": "VOIX_OFF",
            "status": "EN_COURS",
            "description": "Expliquer le skip",
        },
    )
    client.post(
        "/markers/new",
        data={
            "video_project": "Vidéo PB",
            "run_id": "",
            "timecode": "00:30",
            "marker_type": "CLIP",
            "status": "A_FAIRE",
            "description": "Intro",
        },
    )

    reponse = client.get("/export/markers.json")
    assert reponse.status_code == 200
    data = json.loads(reponse.get_data(as_text=True))
    assert len(data) == 2
    # Trié par timecode croissant (00:30 avant 04:15)
    assert data[0]["timecode"] == "00:30"
    assert data[0]["run_id"] is None
    assert data[1]["timecode"] == "04:15"
    assert data[1]["run_id"] == run_id
    assert data[1]["marker_type_label"] == "Voix off"
    assert data[1]["status_label"] == "En cours"


def test_export_runs_json(client):  # EX-04
    client.post(
        "/runs/new",
        data={
            "run_date": "2026-11-26",
            "category": "100%",
            "time": "42:10.500",
            "status": "PB",
            "notes": "Solide",
        },
    )

    reponse = client.get("/export/runs.json")
    assert reponse.status_code == 200
    data = json.loads(reponse.get_data(as_text=True))
    assert len(data) == 1
    assert data[0]["category"] == "100%"
    assert data[0]["time"] == "42:10.500"
    assert data[0]["time_ms"] == 2_530_500
    assert data[0]["status_label"] == "PB"


def test_export_markdown(client):  # EX-03
    client.post(
        "/notes/new",
        data={
            "title": "Fiche Finale",
            "category": "Any%",
            "tags": "fin",
            "content": "Dernier boss",
        },
    )
    client.post(
        "/runs/new",
        data={"run_date": "2026-11-26", "category": "Any%", "time": "10:00", "status": "PB"},
    )
    client.post(
        "/markers/new",
        data={
            "video_project": "Montage Final",
            "timecode": "01:05",
            "marker_type": "EFFET",
            "status": "FAIT",
            "description": "Ralenti | zoom",
        },
    )

    reponse = client.get("/export/cutsheet.md")
    assert reponse.status_code == 200
    assert 'filename="runnote_cutsheet.md"' in reponse.headers["Content-Disposition"]
    texte = reponse.get_data(as_text=True)
    assert "# Export RunNote & CutSheet" in texte
    assert "### Fiche Finale" in texte
    assert "fin" in texte
    assert "### Projet : Montage Final" in texte
    assert "| 01:05 | Effet | Fait |" in texte
    assert "Ralenti / zoom" in texte
    assert "| 2026-11-26 | Any% | 10:00 | PB |" in texte
