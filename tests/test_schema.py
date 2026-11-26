"""Tests du schéma SQL : vérifient que la base applique bien les règles de gestion."""
import sqlite3

import pytest


# ---------- Petites fonctions d'aide ----------

def ajouter_run(conn, statut="PB", temps_ms=60000):
    """Insère une run valide et renvoie son identifiant."""
    curseur = conn.execute(
        "INSERT INTO runs (run_date, category, time_ms, status) VALUES (?, ?, ?, ?)",
        ("2026-12-01", "Any%", temps_ms, statut),
    )
    return curseur.lastrowid


def ajouter_marqueur(conn, run_id=None):
    """Insère un marqueur valide et renvoie son identifiant."""
    curseur = conn.execute(
        "INSERT INTO markers (video_project, run_id, timecode_ms, marker_type) "
        "VALUES (?, ?, ?, ?)",
        ("Video 1", run_id, 5000, "CLIP"),
    )
    return curseur.lastrowid


# ---------- Tests ----------

def test_les_cinq_tables_existent(conn):
    lignes = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    noms = {ligne["name"] for ligne in lignes}
    attendues = {"route_notes", "tags", "route_note_tags", "runs", "markers"}
    assert attendues <= noms


def test_cles_etrangeres_activees(conn):
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_titre_vide_refuse(conn):  # RG-01
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO route_notes (title) VALUES ('   ')")


def test_statut_de_run_inconnu_refuse(conn):  # RG-02
    with pytest.raises(sqlite3.IntegrityError):
        ajouter_run(conn, statut="BIDON")


def test_temps_negatif_refuse(conn):  # RG-03
    with pytest.raises(sqlite3.IntegrityError):
        ajouter_run(conn, temps_ms=-1)


def test_statut_de_marqueur_par_defaut(conn):  # RG-05
    marqueur_id = ajouter_marqueur(conn)
    ligne = conn.execute("SELECT status FROM markers WHERE id = ?", (marqueur_id,)).fetchone()
    assert ligne["status"] == "A_FAIRE"


def test_nom_de_tag_unique(conn):  # RG-10
    conn.execute("INSERT INTO tags (name) VALUES ('craft')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO tags (name) VALUES ('craft')")


def test_marqueur_vers_run_inexistante_refuse(conn):
    with pytest.raises(sqlite3.IntegrityError):
        ajouter_marqueur(conn, run_id=999)


def test_supprimer_une_run_garde_ses_marqueurs(conn):  # RG-06
    run_id = ajouter_run(conn)
    marqueur_id = ajouter_marqueur(conn, run_id=run_id)
    conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
    ligne = conn.execute("SELECT run_id FROM markers WHERE id = ?", (marqueur_id,)).fetchone()
    assert ligne is not None          # le marqueur existe toujours
    assert ligne["run_id"] is None    # mais n'est plus rattaché à la run


def test_supprimer_une_fiche_supprime_ses_liens_mais_pas_les_tags(conn):
    fiche_id = conn.execute("INSERT INTO route_notes (title) VALUES ('Route A')").lastrowid
    tag_id = conn.execute("INSERT INTO tags (name) VALUES ('craft')").lastrowid
    conn.execute("INSERT INTO route_note_tags VALUES (?, ?)", (fiche_id, tag_id))

    conn.execute("DELETE FROM route_notes WHERE id = ?", (fiche_id,))

    nb_liens = conn.execute("SELECT COUNT(*) FROM route_note_tags").fetchone()[0]
    nb_tags = conn.execute("SELECT COUNT(*) FROM tags").fetchone()[0]
    assert nb_liens == 0
    assert nb_tags == 1
