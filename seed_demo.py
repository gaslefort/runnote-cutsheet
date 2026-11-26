"""Script de démonstration : remplit la base avec des données fictives réalistes.

Utilisation (depuis la racine du projet, avec l'environnement virtuel activé) :
    python seed_demo.py          # insère les données si la base est vide
    python seed_demo.py --reset  # vide la base puis insère les données de démo
"""
import argparse

from app import create_app
from db import get_db
from routes.notes import parse_tags, sync_note_tags


DEMO_NOTES = [
    {
        "title": "Overworld 1.16.1 — Priorités de craft et portail",
        "category": "Any% RSG",
        "tags": "craft, overworld, depart",
        "content": (
            "1. Bois puis pierre : pioche, hache, pelle (et four si besoin).\n"
            "2. Village (lits, foin, fer du golem) ou épave / ruined portal.\n"
            "3. Seau d'eau + lac de lave pour monter le portail et briquet."
        ),
    },
    {
        "title": "Nether — Bastion (troc) et Forteresse",
        "category": "Any% RSG",
        "tags": "nether, bastion, forteresse",
        "content": (
            "1. Repérer le bastion (pie chart / E-ray) et récupérer l'or.\n"
            "2. Troquer avec les Piglins : 12+ Ender Pearls, string, Fire Res.\n"
            "3. Forteresse : 6 à 7 Blaze Rods puis blind travel vers l'anneau."
        ),
    },
    {
        "title": "Stronghold et One-Cycle du Dragon (End)",
        "category": "Any% RSG",
        "tags": "stronghold, end, one-cycle",
        "content": (
            "1. Lancer 1 à 2 Eyes of Ender et trianguler la position du portail.\n"
            "2. Préparer 4 à 6 lits (laine + planches) avant d'entrer dans l'End.\n"
            "3. Au perchement sur la fontaine, poser le bloc et enchaîner les lits."
        ),
    },
    {
        "title": "Règles de découpage des splits (LiveSplit)",
        "category": "Splits",
        "tags": "splits, entrainement",
        "content": (
            "Splits Any% RSG : Enter Nether -> Bastion -> Fortress -> Blind "
            "-> Stronghold -> Enter End -> Finish.\n"
            "En cas de reset, noter la cause (manque de perles, blaze RNG, etc.)."
        ),
    },
]

DEMO_RUNS = [
    (
        "2026-11-26",
        "Any% RSG",
        1_122_350,
        "PB",
        "Bon bastion Housing + blind à 11:30, one-cycle 4 lits propre.",
    ),
    (
        "2026-11-25",
        "Any% RSG",
        1_275_000,
        "A_ANALYSER",
        "Stronghold trouvé tard (4 yeux), à revoir le calcul d'angle.",
    ),
    (
        "2026-11-25",
        "Any% RSG",
        400_000,
        "RESET",
        "Bastion sans assez de perles après le troc, reset au Nether.",
    ),
    (
        "2026-11-24",
        "Any% SSG",
        292_800,
        "PB",
        "Portail rapide au lac de lave et one-cycle sans erreur.",
    ),
    (
        "2026-11-23",
        "Any% SSG",
        338_000,
        "A_ANALYSER",
        "Perdu 20 s dans le Stronghold avant la salle du portail.",
    ),
    (
        "2026-11-22",
        "Any% RSG",
        1_384_000,
        "A_ANALYSER",
        "Run d'échauffement stable, entrée Nether en 03:10.",
    ),
]


def seed_database(app, reset=False):
    """Insère les données fictives de démonstration dans la base de l'application."""
    with app.app_context():
        base = get_db()
        nb_existant = (
            base.execute("SELECT COUNT(*) FROM route_notes").fetchone()[0]
            + base.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
            + base.execute("SELECT COUNT(*) FROM markers").fetchone()[0]
        )

        if nb_existant > 0 and not reset:
            return False

        if reset:
            base.execute("DELETE FROM route_note_tags")
            base.execute("DELETE FROM tags")
            base.execute("DELETE FROM markers")
            base.execute("DELETE FROM runs")
            base.execute("DELETE FROM route_notes")

        for note in DEMO_NOTES:
            curseur = base.execute(
                "INSERT INTO route_notes (title, category, content) VALUES (?, ?, ?)",
                (note["title"], note["category"], note["content"]),
            )
            sync_note_tags(base, curseur.lastrowid, parse_tags(note["tags"]))

        run_ids = []
        for run_date, category, time_ms, status, notes in DEMO_RUNS:
            curseur = base.execute(
                "INSERT INTO runs (run_date, category, time_ms, status, notes) "
                "VALUES (?, ?, ?, ?, ?)",
                (run_date, category, time_ms, status, notes),
            )
            run_ids.append(curseur.lastrowid)

        demo_markers = [
            (
                "PB 18:42 Any% RSG (1.16.1)",
                run_ids[0],
                165_000,
                "CLIP",
                "Garder la construction rapide du portail au seau de lave.",
                "FAIT",
            ),
            (
                "PB 18:42 Any% RSG (1.16.1)",
                run_ids[0],
                500_000,
                "EFFET",
                "Zoom sur le troc des Piglins quand les dernières perles tombent.",
                "EN_COURS",
            ),
            (
                "PB 18:42 Any% RSG (1.16.1)",
                run_ids[0],
                1_090_000,
                "TRANSITION",
                "Fondu + musique juste avant le one-cycle du Dragon.",
                "A_FAIRE",
            ),
            (
                "Compilation Resets & Tuto Nether",
                run_ids[2],
                75_000,
                "CLIP",
                "Fail : chute dans la lave juste en sortant de la forteresse.",
                "FAIT",
            ),
            (
                "Compilation Resets & Tuto Nether",
                None,
                25_000,
                "VOIX_OFF",
                "Expliquer le blind travel et comment viser l'anneau du Stronghold.",
                "A_FAIRE",
            ),
        ]
        base.executemany(
            "INSERT INTO markers "
            "(video_project, run_id, timecode_ms, marker_type, description, status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            demo_markers,
        )
        base.commit()
        return True


def main():
    """Point d'entrée en ligne de commande pour peupler la base locale."""
    parser = argparse.ArgumentParser(
        description="Remplit la base locale avec des données fictives de démonstration."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Efface les données actuelles avant d'insérer les données de démonstration.",
    )
    args = parser.parse_args()

    app = create_app()
    insere = seed_database(app, reset=args.reset)
    if insere:
        print("Données de démonstration insérées avec succès (4 fiches, 6 runs, 5 marqueurs).")
    else:
        print(
            "La base contient déjà des données. "
            "Relance avec « python seed_demo.py --reset » pour les remplacer."
        )


if __name__ == "__main__":
    main()
