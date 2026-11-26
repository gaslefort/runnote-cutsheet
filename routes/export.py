"""Routes du module Export : téléchargement JSON et Markdown (EX-01 à EX-04)."""
import json

from flask import Blueprint, Response, render_template

from db import get_db
from routes.notes import get_tags_by_note
from utils import MARKER_STATUSES, MARKER_TYPES, RUN_STATUSES, format_duration

bp = Blueprint("export", __name__)


def _download_response(contenu, mimetype, filename):
    """Prépare une réponse HTTP déclenchant le téléchargement d'un fichier."""
    return Response(
        contenu,
        mimetype=mimetype,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _fetch_notes_data(base):
    """Récupère les fiches de route avec leurs tags pour l'export."""
    rows = base.execute(
        "SELECT id, title, category, content, created_at, updated_at "
        "FROM route_notes ORDER BY updated_at DESC, id DESC"
    ).fetchall()
    tags_by_note = get_tags_by_note(base, [row["id"] for row in rows])
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "category": row["category"],
            "tags": tags_by_note.get(row["id"], []),
            "content": row["content"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
        for row in rows
    ]


def _fetch_markers_data(base):
    """Récupère les marqueurs de montage triés par projet et timecode."""
    rows = base.execute(
        "SELECT m.id, m.video_project, m.run_id, m.timecode_ms, "
        "m.marker_type, m.description, m.status, "
        "r.run_date, r.category AS run_category, r.time_ms AS run_time_ms "
        "FROM markers m "
        "LEFT JOIN runs r ON r.id = m.run_id "
        "ORDER BY m.video_project ASC, m.timecode_ms ASC, m.id ASC"
    ).fetchall()
    return [
        {
            "id": row["id"],
            "video_project": row["video_project"],
            "run_id": row["run_id"],
            "run_label": (
                f"{row['run_date']} - {row['run_category']} "
                f"({format_duration(row['run_time_ms'])})"
                if row["run_id"] is not None
                else None
            ),
            "timecode": format_duration(row["timecode_ms"]),
            "timecode_ms": row["timecode_ms"],
            "marker_type": row["marker_type"],
            "marker_type_label": MARKER_TYPES.get(row["marker_type"], row["marker_type"]),
            "description": row["description"],
            "status": row["status"],
            "status_label": MARKER_STATUSES.get(row["status"], row["status"]),
        }
        for row in rows
    ]


def _fetch_runs_data(base):
    """Récupère les runs triées de la plus récente à la plus ancienne."""
    rows = base.execute(
        "SELECT id, run_date, category, time_ms, status, notes "
        "FROM runs ORDER BY run_date DESC, id DESC"
    ).fetchall()
    return [
        {
            "id": row["id"],
            "run_date": row["run_date"],
            "category": row["category"],
            "time": format_duration(row["time_ms"]),
            "time_ms": row["time_ms"],
            "status": row["status"],
            "status_label": RUN_STATUSES.get(row["status"], row["status"]),
            "notes": row["notes"],
        }
        for row in rows
    ]


def _clean_md_cell(value):
    """Nettoie un texte pour qu'il tienne proprement dans une cellule Markdown."""
    if not value:
        return "—"
    return str(value).replace("\r\n", " ").replace("\n", " ").replace("|", "/")


@bp.route("/export")
def export_home():
    """Page récapitulative proposant les exports JSON et Markdown."""
    base = get_db()
    counts = {
        "notes": base.execute("SELECT COUNT(*) FROM route_notes").fetchone()[0],
        "markers": base.execute("SELECT COUNT(*) FROM markers").fetchone()[0],
        "runs": base.execute("SELECT COUNT(*) FROM runs").fetchone()[0],
    }
    return render_template("export/index.html", counts=counts)


@bp.route("/export/notes.json")
def export_notes_json():
    """Exporte les fiches de route (avec tags) au format JSON (EX-01)."""
    data = _fetch_notes_data(get_db())
    contenu = json.dumps(data, ensure_ascii=False, indent=2)
    return _download_response(
        contenu, "application/json; charset=utf-8", "route_notes.json"
    )


@bp.route("/export/markers.json")
def export_markers_json():
    """Exporte les marqueurs de montage au format JSON (EX-02)."""
    data = _fetch_markers_data(get_db())
    contenu = json.dumps(data, ensure_ascii=False, indent=2)
    return _download_response(
        contenu, "application/json; charset=utf-8", "edit_markers.json"
    )


@bp.route("/export/runs.json")
def export_runs_json():
    """Exporte le journal de runs au format JSON (EX-04)."""
    data = _fetch_runs_data(get_db())
    contenu = json.dumps(data, ensure_ascii=False, indent=2)
    return _download_response(
        contenu, "application/json; charset=utf-8", "session_runs.json"
    )


@bp.route("/export/cutsheet.md")
def export_markdown():
    """Exporte les fiches, marqueurs et runs dans un fichier Markdown (EX-03, EX-04)."""
    base = get_db()
    notes = _fetch_notes_data(base)
    markers = _fetch_markers_data(base)
    runs = _fetch_runs_data(base)

    lignes = ["# Export RunNote & CutSheet", ""]

    # Section Fiches de route
    lignes.extend(["## Fiches de route", ""])
    if not notes:
        lignes.extend(["_Aucune fiche de route._", ""])
    else:
        for note in notes:
            tags_texte = ", ".join(note["tags"]) if note["tags"] else "aucun"
            categorie = note["category"] or "Sans catégorie"
            lignes.append(f"### {note['title']}")
            lignes.append(
                f"- **Catégorie** : {categorie} | **Tags** : {tags_texte} | "
                f"**Modifiée le** : {note['updated_at'][:16]}"
            )
            lignes.append("")
            lignes.append(note["content"] or "_Aucun contenu._")
            lignes.append("")

    # Section Marqueurs de montage
    lignes.extend(["## Marqueurs de montage", ""])
    if not markers:
        lignes.extend(["_Aucun marqueur de montage._", ""])
    else:
        projet_courant = None
        for marker in markers:
            if marker["video_project"] != projet_courant:
                if projet_courant is not None:
                    lignes.append("")
                projet_courant = marker["video_project"]
                lignes.extend(
                    [
                        f"### Projet : {projet_courant}",
                        "",
                        "| Timecode | Type | Statut | Run liée | Description |",
                        "|---|---|---|---|---|",
                    ]
                )
            lignes.append(
                f"| {marker['timecode']} | {marker['marker_type_label']} | "
                f"{marker['status_label']} | {_clean_md_cell(marker['run_label'])} | "
                f"{_clean_md_cell(marker['description'])} |"
            )
        lignes.append("")

    # Section Journal de runs (EX-04)
    lignes.extend(["## Journal de runs", ""])
    if not runs:
        lignes.extend(["_Aucune run enregistrée._", ""])
    else:
        lignes.extend(
            [
                "| Date | Catégorie | Temps | Statut | Notes |",
                "|---|---|---|---|---|",
            ]
        )
        for run in runs:
            lignes.append(
                f"| {run['run_date']} | {_clean_md_cell(run['category'])} | "
                f"{run['time']} | {run['status_label']} | "
                f"{_clean_md_cell(run['notes'])} |"
            )
        lignes.append("")

    return _download_response(
        "\n".join(lignes), "text/markdown; charset=utf-8", "runnote_cutsheet.md"
    )
