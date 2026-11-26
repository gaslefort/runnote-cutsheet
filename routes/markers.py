"""Routes du module EditMarkers : gestion des marqueurs de montage (contrôleur)."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from db import get_db
from utils import (
    MARKER_STATUSES,
    MARKER_TYPES,
    RUN_STATUSES,
    format_duration,
    parse_duration,
)

bp = Blueprint("markers", __name__)


def get_marker_or_404(base, marker_id):
    """Récupère un marqueur par son identifiant ou renvoie une erreur 404."""
    marker = base.execute(
        "SELECT id, video_project, run_id, timecode_ms, marker_type, "
        "description, status "
        "FROM markers WHERE id = ?",
        (marker_id,),
    ).fetchone()
    if marker is None:
        abort(404)
    return marker


def _get_run_choices(base):
    """Retourne la liste des runs disponibles pour la liste déroulante du formulaire."""
    rows = base.execute(
        "SELECT id, run_date, category, time_ms, status "
        "FROM runs ORDER BY run_date DESC, id DESC"
    ).fetchall()
    return [
        {
            "id": str(row["id"]),
            "label": (
                f"{row['run_date']} — {row['category']} "
                f"({format_duration(row['time_ms'])}, "
                f"{RUN_STATUSES.get(row['status'], row['status'])})"
            ),
        }
        for row in rows
    ]


def _validate_marker_form(base, form):
    """Extrait et valide les champs d'un marqueur (RG-05, RG-06, RG-07).

    Retourne (form_data, timecode_ms, run_id_int, errors).
    """
    form_data = {
        "video_project": form.get("video_project", "").strip(),
        "run_id": form.get("run_id", "").strip(),
        "timecode": form.get("timecode", "").strip(),
        "marker_type": form.get("marker_type", "").strip(),
        "status": form.get("status", "A_FAIRE").strip() or "A_FAIRE",
        "description": form.get("description", "").strip(),
    }
    errors = []
    timecode_ms = None
    run_id_int = None

    # Projet vidéo obligatoire (RG-06)
    if not form_data["video_project"]:
        errors.append("Le nom du projet vidéo est obligatoire.")

    # Rattachement à une run facultatif (RG-06)
    if form_data["run_id"]:
        try:
            run_id_int = int(form_data["run_id"])
        except ValueError:
            errors.append("La run sélectionnée est invalide.")
        else:
            existe = base.execute(
                "SELECT 1 FROM runs WHERE id = ?", (run_id_int,)
            ).fetchone()
            if existe is None:
                errors.append("La run sélectionnée est introuvable.")

    # Timecode obligatoire et valide (RG-07)
    try:
        timecode_ms = parse_duration(form_data["timecode"])
    except ValueError:
        errors.append(
            "Le timecode est invalide (format attendu : mm:ss ou h:mm:ss, "
            "ex. 01:25 ou 1:02:10)."
        )

    # Type et statut valides (RG-05)
    if form_data["marker_type"] not in MARKER_TYPES:
        errors.append("Le type de marqueur sélectionné est invalide.")
    if form_data["status"] not in MARKER_STATUSES:
        errors.append("Le statut sélectionné est invalide.")

    return form_data, timecode_ms, run_id_int, errors


@bp.route("/markers")
def list_markers():
    """Affiche les marqueurs triés par timecode, avec filtres (EM-02, EM-06)."""
    base = get_db()
    selected_project = request.args.get("project", "").strip()
    selected_status = request.args.get("status", "").strip()
    selected_type = request.args.get("type", "").strip()

    sql = (
        "SELECT m.id, m.video_project, m.run_id, m.timecode_ms, "
        "m.marker_type, m.description, m.status, "
        "r.run_date, r.category AS run_category, r.time_ms AS run_time_ms "
        "FROM markers m "
        "LEFT JOIN runs r ON r.id = m.run_id"
    )
    conditions = []
    params = []

    if selected_project:
        conditions.append("m.video_project = ?")
        params.append(selected_project)
    if selected_status:
        conditions.append("m.status = ?")
        params.append(selected_status)
    if selected_type:
        conditions.append("m.marker_type = ?")
        params.append(selected_type)

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    # Tri par projet vidéo puis par timecode croissant (EM-02)
    sql += " ORDER BY m.video_project ASC, m.timecode_ms ASC, m.id ASC"
    rows = base.execute(sql, params).fetchall()

    markers = [
        {
            "id": row["id"],
            "video_project": row["video_project"],
            "run_label": (
                f"{row['run_date']} — {row['run_category']} "
                f"({format_duration(row['run_time_ms'])})"
                if row["run_id"] is not None
                else None
            ),
            "timecode_formatted": format_duration(row["timecode_ms"]),
            "marker_type": row["marker_type"],
            "type_label": MARKER_TYPES.get(row["marker_type"], row["marker_type"]),
            "description": row["description"],
            "status": row["status"],
            "status_label": MARKER_STATUSES.get(row["status"], row["status"]),
        }
        for row in rows
    ]

    projects = [
        row["video_project"]
        for row in base.execute(
            "SELECT DISTINCT video_project FROM markers ORDER BY video_project"
        ).fetchall()
    ]

    return render_template(
        "markers/list.html",
        markers=markers,
        projects=projects,
        marker_types=MARKER_TYPES,
        marker_statuses=MARKER_STATUSES,
        selected_project=selected_project,
        selected_status=selected_status,
        selected_type=selected_type,
    )


@bp.route("/markers/new", methods=["GET", "POST"])
def create_marker():
    """Affiche le formulaire d'ajout ou crée un nouveau marqueur (EM-01)."""
    base = get_db()
    form_data = {
        "video_project": "",
        "run_id": "",
        "timecode": "",
        "marker_type": "CLIP",
        "status": "A_FAIRE",  # RG-05 : valeur par défaut
        "description": "",
    }
    status_code = 200

    if request.method == "POST":
        form_data, timecode_ms, run_id_int, errors = _validate_marker_form(
            base, request.form
        )
        if not errors:
            base.execute(
                "INSERT INTO markers "
                "(video_project, run_id, timecode_ms, marker_type, description, status) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    form_data["video_project"],
                    run_id_int,
                    timecode_ms,
                    form_data["marker_type"],
                    form_data["description"] or None,
                    form_data["status"],
                ),
            )
            base.commit()
            flash("Marqueur de montage créé avec succès.", "success")
            return redirect(url_for("markers.list_markers"))

        for message in errors:
            flash(message, "danger")
        status_code = 400

    return (
        render_template(
            "markers/form.html",
            page_title="Nouveau marqueur de montage",
            submit_label="Enregistrer le marqueur",
            form_data=form_data,
            run_choices=_get_run_choices(base),
            marker_types=MARKER_TYPES,
            marker_statuses=MARKER_STATUSES,
        ),
        status_code,
    )


@bp.route("/markers/<int:marker_id>/edit", methods=["GET", "POST"])
def edit_marker(marker_id):
    """Modifie un marqueur de montage existant (EM-03)."""
    base = get_db()
    marker = get_marker_or_404(base, marker_id)
    form_data = {
        "video_project": marker["video_project"],
        "run_id": str(marker["run_id"]) if marker["run_id"] is not None else "",
        "timecode": format_duration(marker["timecode_ms"]),
        "marker_type": marker["marker_type"],
        "status": marker["status"],
        "description": marker["description"] or "",
    }
    status_code = 200

    if request.method == "POST":
        form_data, timecode_ms, run_id_int, errors = _validate_marker_form(
            base, request.form
        )
        if not errors:
            base.execute(
                "UPDATE markers "
                "SET video_project = ?, run_id = ?, timecode_ms = ?, "
                "marker_type = ?, description = ?, status = ? "
                "WHERE id = ?",
                (
                    form_data["video_project"],
                    run_id_int,
                    timecode_ms,
                    form_data["marker_type"],
                    form_data["description"] or None,
                    form_data["status"],
                    marker_id,
                ),
            )
            base.commit()
            flash("Marqueur modifié avec succès.", "success")
            return redirect(url_for("markers.list_markers"))

        for message in errors:
            flash(message, "danger")
        status_code = 400

    return (
        render_template(
            "markers/form.html",
            page_title="Modifier le marqueur",
            submit_label="Enregistrer les modifications",
            form_data=form_data,
            run_choices=_get_run_choices(base),
            marker_types=MARKER_TYPES,
            marker_statuses=MARKER_STATUSES,
        ),
        status_code,
    )


@bp.route("/markers/<int:marker_id>/status", methods=["POST"])
def update_marker_status(marker_id):
    """Change rapidement le statut d'un marqueur depuis la liste (EM-05, RG-05)."""
    base = get_db()
    get_marker_or_404(base, marker_id)
    new_status = request.form.get("status", "").strip()

    if new_status not in MARKER_STATUSES:
        flash("Le statut demandé est invalide.", "danger")
    else:
        base.execute(
            "UPDATE markers SET status = ? WHERE id = ?",
            (new_status, marker_id),
        )
        base.commit()
        flash(
            f"Statut mis à jour : {MARKER_STATUSES[new_status]}.",
            "success",
        )

    return redirect(
        url_for(
            "markers.list_markers",
            project=request.form.get("filter_project") or None,
            status=request.form.get("filter_status") or None,
            type=request.form.get("filter_type") or None,
        )
    )


@bp.route("/markers/<int:marker_id>/delete", methods=["POST"])
def delete_marker(marker_id):
    """Supprime un marqueur après confirmation côté interface (EM-04, RG-08)."""
    base = get_db()
    get_marker_or_404(base, marker_id)
    base.execute("DELETE FROM markers WHERE id = ?", (marker_id,))
    base.commit()
    flash("Marqueur supprimé.", "success")
    return redirect(url_for("markers.list_markers"))
