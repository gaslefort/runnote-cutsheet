"""Routes du module SessionRuns : journal de runs et statistiques (contrôleur)."""
from datetime import date, datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from db import get_db
from utils import RUN_STATUSES, format_duration, parse_duration

bp = Blueprint("runs", __name__)


def get_run_or_404(base, run_id):
    """Récupère une run par son identifiant ou renvoie une erreur 404."""
    run = base.execute(
        "SELECT id, run_date, category, time_ms, status, notes "
        "FROM runs WHERE id = ?",
        (run_id,),
    ).fetchone()
    if run is None:
        abort(404)
    return run


def _format_percent(part, total):
    """Calcule un pourcentage lisible (ex. « 50 » ou « 33.3 »)."""
    if total <= 0:
        return "0"
    pourcent = round((part / total) * 100, 1)
    if pourcent.is_integer():
        return str(int(pourcent))
    return f"{pourcent:.1f}"


def compute_run_stats(base):
    """Calcule les statistiques globales du journal (SR-05, RG-04)."""
    # Répartition par statut (un seul SELECT GROUP BY)
    rows_statut = base.execute(
        "SELECT status, COUNT(*) AS nb FROM runs GROUP BY status"
    ).fetchall()
    comptes = {row["status"]: row["nb"] for row in rows_statut}
    total_runs = sum(comptes.values())

    repartition = []
    for code, libelle in RUN_STATUSES.items():
        nb = comptes.get(code, 0)
        repartition.append(
            {
                "code": code,
                "label": libelle,
                "count": nb,
                "percent": _format_percent(nb, total_runs),
            }
        )

    # Meilleur temps par catégorie, en excluant les runs au statut RESET (RG-04)
    rows_best = base.execute(
        "SELECT category, MIN(time_ms) AS best_time_ms "
        "FROM runs "
        "WHERE status != 'RESET' "
        "GROUP BY category "
        "ORDER BY category"
    ).fetchall()
    best_times = [
        {
            "category": row["category"],
            "time_formatted": format_duration(row["best_time_ms"]),
        }
        for row in rows_best
    ]

    return {
        "total_runs": total_runs,
        "repartition": repartition,
        "best_times": best_times,
    }


def _validate_run_form(form):
    """Extrait et valide les champs du formulaire d'une run (RG-02, RG-03, RG-09).

    Retourne (form_data, time_ms, errors).
    """
    form_data = {
        "run_date": form.get("run_date", "").strip(),
        "category": form.get("category", "").strip(),
        "time": form.get("time", "").strip(),
        "status": form.get("status", "").strip(),
        "notes": form.get("notes", "").strip(),
    }
    errors = []
    time_ms = None

    # Validation de la date (RG-03) : format strict AAAA-MM-JJ
    if not form_data["run_date"] or len(form_data["run_date"]) != 10:
        errors.append("La date de la run est obligatoire (format AAAA-MM-JJ).")
    else:
        try:
            datetime.strptime(form_data["run_date"], "%Y-%m-%d")
        except ValueError:
            errors.append("La date saisie n'est pas une date valide.")

    # Validation de la catégorie (RG-09)
    if not form_data["category"]:
        errors.append("La catégorie ou le mode de la run est obligatoire.")

    # Validation du temps (RG-03)
    try:
        time_ms = parse_duration(form_data["time"])
    except ValueError:
        errors.append(
            "Le temps saisi est invalide (format attendu : mm:ss ou h:mm:ss, "
            "ex. 12:34 ou 1:05:20.500)."
        )

    # Validation du statut (RG-02)
    if form_data["status"] not in RUN_STATUSES:
        errors.append("Le statut sélectionné est invalide.")

    return form_data, time_ms, errors


@bp.route("/runs")
def list_runs():
    """Affiche le journal des runs (plus récente -> plus ancienne), stats et filtres."""
    base = get_db()
    selected_status = request.args.get("status", "").strip()
    selected_category = request.args.get("category", "").strip()

    sql = "SELECT id, run_date, category, time_ms, status, notes FROM runs"
    conditions = []
    params = []

    if selected_status:
        conditions.append("status = ?")
        params.append(selected_status)
    if selected_category:
        conditions.append("category = ?")
        params.append(selected_category)

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY run_date DESC, id DESC"  # SR-02 : plus récente en premier

    rows = base.execute(sql, params).fetchall()
    runs = [
        {
            "id": row["id"],
            "run_date": row["run_date"],
            "category": row["category"],
            "time_formatted": format_duration(row["time_ms"]),
            "status": row["status"],
            "status_label": RUN_STATUSES.get(row["status"], row["status"]),
            "notes": row["notes"],
        }
        for row in rows
    ]

    categories = [
        row["category"]
        for row in base.execute(
            "SELECT DISTINCT category FROM runs ORDER BY category"
        ).fetchall()
    ]
    stats = compute_run_stats(base)

    return render_template(
        "runs/list.html",
        runs=runs,
        stats=stats,
        statuses=RUN_STATUSES,
        categories=categories,
        selected_status=selected_status,
        selected_category=selected_category,
    )


@bp.route("/runs/new", methods=["GET", "POST"])
def create_run():
    """Affiche le formulaire d'ajout ou enregistre une nouvelle run (SR-01)."""
    form_data = {
        "run_date": date.today().isoformat(),  # RG-03 : date du jour par défaut
        "category": "",
        "time": "",
        "status": "A_ANALYSER",
        "notes": "",
    }
    status_code = 200

    if request.method == "POST":
        form_data, time_ms, errors = _validate_run_form(request.form)
        if not errors:
            base = get_db()
            base.execute(
                "INSERT INTO runs (run_date, category, time_ms, status, notes) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    form_data["run_date"],
                    form_data["category"],
                    time_ms,
                    form_data["status"],
                    form_data["notes"] or None,
                ),
            )
            base.commit()
            flash("Run enregistrée avec succès.", "success")
            return redirect(url_for("runs.list_runs"))

        for message in errors:
            flash(message, "danger")
        status_code = 400

    return (
        render_template(
            "runs/form.html",
            page_title="Nouvelle run",
            submit_label="Enregistrer la run",
            form_data=form_data,
            statuses=RUN_STATUSES,
        ),
        status_code,
    )


@bp.route("/runs/<int:run_id>/edit", methods=["GET", "POST"])
def edit_run(run_id):
    """Modifie une run existante (SR-03)."""
    base = get_db()
    run = get_run_or_404(base, run_id)
    form_data = {
        "run_date": run["run_date"],
        "category": run["category"],
        "time": format_duration(run["time_ms"]),
        "status": run["status"],
        "notes": run["notes"] or "",
    }
    status_code = 200

    if request.method == "POST":
        form_data, time_ms, errors = _validate_run_form(request.form)
        if not errors:
            base.execute(
                "UPDATE runs "
                "SET run_date = ?, category = ?, time_ms = ?, status = ?, notes = ? "
                "WHERE id = ?",
                (
                    form_data["run_date"],
                    form_data["category"],
                    time_ms,
                    form_data["status"],
                    form_data["notes"] or None,
                    run_id,
                ),
            )
            base.commit()
            flash("Run modifiée avec succès.", "success")
            return redirect(url_for("runs.list_runs"))

        for message in errors:
            flash(message, "danger")
        status_code = 400

    return (
        render_template(
            "runs/form.html",
            page_title="Modifier la run",
            submit_label="Enregistrer les modifications",
            form_data=form_data,
            statuses=RUN_STATUSES,
        ),
        status_code,
    )


@bp.route("/runs/<int:run_id>/delete", methods=["POST"])
def delete_run(run_id):
    """Supprime une run après confirmation côté interface (SR-04, RG-08)."""
    base = get_db()
    get_run_or_404(base, run_id)
    base.execute("DELETE FROM runs WHERE id = ?", (run_id,))
    base.commit()
    flash("Run supprimée.", "success")
    return redirect(url_for("runs.list_runs"))
