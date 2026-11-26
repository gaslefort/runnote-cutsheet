"""Routes du module RouteNotes : gestion des fiches de route (couche « contrôleur »)."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from db import get_db

bp = Blueprint("notes", __name__)


def parse_tags(raw_tags):
    """Transforme une chaîne de tags séparés par des virgules en liste normalisée.

    Règle RG-10 : noms en minuscules, sans espaces au début/à la fin et sans doublons.
    """
    if not raw_tags:
        return []
    cleaned = []
    seen = set()
    for part in raw_tags.split(","):
        tag = part.strip().lower()
        if tag and tag not in seen:
            cleaned.append(tag)
            seen.add(tag)
    return cleaned


def get_note_or_404(base, note_id):
    """Récupère une fiche par son identifiant ou renvoie une erreur 404."""
    note = base.execute(
        "SELECT id, title, category, content, created_at, updated_at "
        "FROM route_notes WHERE id = ?",
        (note_id,),
    ).fetchone()
    if note is None:
        abort(404)
    return note


def get_tags_by_note(base, note_ids):
    """Retourne un dictionnaire {id_fiche: [tag1, tag2, ...]} pour les fiches données."""
    if not note_ids:
        return {}

    tags_by_note = {note_id: [] for note_id in note_ids}
    if len(note_ids) == 1:
        rows = base.execute(
            "SELECT rnt.route_note_id, t.name "
            "FROM route_note_tags rnt "
            "JOIN tags t ON t.id = rnt.tag_id "
            "WHERE rnt.route_note_id = ? "
            "ORDER BY t.name",
            (note_ids[0],),
        ).fetchall()
    else:
        rows = base.execute(
            "SELECT rnt.route_note_id, t.name "
            "FROM route_note_tags rnt "
            "JOIN tags t ON t.id = rnt.tag_id "
            "ORDER BY t.name"
        ).fetchall()

    for row in rows:
        if row["route_note_id"] in tags_by_note:
            tags_by_note[row["route_note_id"]].append(row["name"])
    return tags_by_note


def sync_note_tags(base, note_id, tag_names):
    """Met à jour les tags associés à une fiche dans la table de liaison."""
    # On remplace les anciens liens de cette fiche par les nouveaux
    base.execute("DELETE FROM route_note_tags WHERE route_note_id = ?", (note_id,))
    for tag_name in tag_names:
        # INSERT OR IGNORE évite une erreur si le tag existe déjà (RG-10)
        base.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag_name,))
        tag_row = base.execute(
            "SELECT id FROM tags WHERE name = ?", (tag_name,)
        ).fetchone()
        base.execute(
            "INSERT OR IGNORE INTO route_note_tags (route_note_id, tag_id) VALUES (?, ?)",
            (note_id, tag_row["id"]),
        )


def _read_note_form(form):
    """Extrait et nettoie les champs envoyés par le formulaire d'une fiche."""
    return {
        "title": form.get("title", "").strip(),
        "category": form.get("category", "").strip(),
        "content": form.get("content", "").strip(),
        "tags": form.get("tags", ""),
    }


@bp.route("/notes")
def list_notes():
    """Affiche la liste des fiches de route, avec recherche éventuelle par mot-clé."""
    base = get_db()
    query = request.args.get("q", "").strip()

    if query:
        pattern = f"%{query}%"
        notes = base.execute(
            "SELECT id, title, category, content, created_at, updated_at "
            "FROM route_notes "
            "WHERE title LIKE ? OR COALESCE(content, '') LIKE ? "
            "ORDER BY updated_at DESC, id DESC",
            (pattern, pattern),
        ).fetchall()
    else:
        notes = base.execute(
            "SELECT id, title, category, content, created_at, updated_at "
            "FROM route_notes "
            "ORDER BY updated_at DESC, id DESC"
        ).fetchall()

    note_ids = [note["id"] for note in notes]
    tags_by_note = get_tags_by_note(base, note_ids)

    return render_template(
        "notes/list.html",
        notes=notes,
        tags_by_note=tags_by_note,
        query=query,
    )


@bp.route("/notes/new", methods=["GET", "POST"])
def create_note():
    """Affiche le formulaire de création ou enregistre une nouvelle fiche (RN-01)."""
    form_data = {"title": "", "category": "", "content": "", "tags": ""}
    status_code = 200

    if request.method == "POST":
        form_data = _read_note_form(request.form)
        if form_data["title"]:  # Règle RG-01 : le titre est obligatoire
            base = get_db()
            curseur = base.execute(
                "INSERT INTO route_notes (title, category, content) VALUES (?, ?, ?)",
                (
                    form_data["title"],
                    form_data["category"] or None,
                    form_data["content"] or None,
                ),
            )
            sync_note_tags(base, curseur.lastrowid, parse_tags(form_data["tags"]))
            base.commit()

            flash("Fiche de route créée avec succès.", "success")
            return redirect(url_for("notes.list_notes"))

        flash("Le titre de la fiche est obligatoire.", "danger")
        status_code = 400

    return (
        render_template(
            "notes/form.html",
            page_title="Nouvelle fiche de route",
            submit_label="Enregistrer la fiche",
            cancel_url=url_for("notes.list_notes"),
            form_data=form_data,
        ),
        status_code,
    )


@bp.route("/notes/<int:note_id>")
def note_detail(note_id):
    """Affiche le détail complet d'une fiche de route (RN-03)."""
    base = get_db()
    note = get_note_or_404(base, note_id)
    tags = get_tags_by_note(base, [note_id]).get(note_id, [])
    return render_template("notes/detail.html", note=note, tags=tags)


@bp.route("/notes/<int:note_id>/edit", methods=["GET", "POST"])
def edit_note(note_id):
    """Modifie une fiche de route existante et met à jour updated_at (RN-04, RG-11)."""
    base = get_db()
    note = get_note_or_404(base, note_id)
    existing_tags = get_tags_by_note(base, [note_id]).get(note_id, [])
    form_data = {
        "title": note["title"],
        "category": note["category"] or "",
        "content": note["content"] or "",
        "tags": ", ".join(existing_tags),
    }
    status_code = 200

    if request.method == "POST":
        form_data = _read_note_form(request.form)
        if form_data["title"]:  # Règle RG-01
            base.execute(
                "UPDATE route_notes "
                "SET title = ?, category = ?, content = ?, updated_at = datetime('now') "
                "WHERE id = ?",
                (
                    form_data["title"],
                    form_data["category"] or None,
                    form_data["content"] or None,
                    note_id,
                ),
            )
            sync_note_tags(base, note_id, parse_tags(form_data["tags"]))
            base.commit()

            flash("Fiche de route modifiée.", "success")
            return redirect(url_for("notes.note_detail", note_id=note_id))

        flash("Le titre de la fiche est obligatoire.", "danger")
        status_code = 400

    return (
        render_template(
            "notes/form.html",
            page_title="Modifier la fiche de route",
            submit_label="Enregistrer les modifications",
            cancel_url=url_for("notes.note_detail", note_id=note_id),
            form_data=form_data,
        ),
        status_code,
    )


@bp.route("/notes/<int:note_id>/delete", methods=["POST"])
def delete_note(note_id):
    """Supprime une fiche de route après confirmation côté interface (RN-05, RG-08)."""
    base = get_db()
    note = get_note_or_404(base, note_id)
    base.execute("DELETE FROM route_notes WHERE id = ?", (note_id,))
    base.commit()
    flash(f"Fiche « {note['title']} » supprimée.", "success")
    return redirect(url_for("notes.list_notes"))
