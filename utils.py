"""Fonctions utilitaires partagées par plusieurs modules (durées et libellés)."""

# Correspondance entre les codes stockés en base et les libellés français (RG-02)
RUN_STATUSES = {
    "PB": "PB",
    "RESET": "Reset",
    "A_ANALYSER": "À analyser",
}

# Types et statuts des marqueurs de montage (EM-01 à EM-06, RG-05)
MARKER_TYPES = {
    "CLIP": "Clip",
    "EFFET": "Effet",
    "TRANSITION": "Transition",
    "VOIX_OFF": "Voix off",
}

MARKER_STATUSES = {
    "A_FAIRE": "À faire",
    "EN_COURS": "En cours",
    "FAIT": "Fait",
}


def parse_duration(texte):
    """Convertit un texte de durée (mm:ss ou h:mm:ss, ms optionnelles) en millisecondes.

    Exemples acceptés : « 05:30 », « 12:34.500 », « 1:02:03 ».
    Lève ValueError si le format est invalide ou si la durée est négative.
    """
    if not isinstance(texte, str):
        raise ValueError("La durée doit être un texte.")

    valeur = texte.strip()
    if not valeur or valeur.startswith("-"):
        raise ValueError("La durée doit être valide et positive ou nulle.")

    # Sépare la partie entière (hh:mm:ss) et les millisecondes éventuelles (.sss)
    if "." in valeur:
        morceaux_point = valeur.split(".")
        if len(morceaux_point) != 2:
            raise ValueError("Format de millisecondes invalide.")
        partie_temps, partie_ms = morceaux_point
        if not (1 <= len(partie_ms) <= 3 and partie_ms.isascii() and partie_ms.isdigit()):
            raise ValueError("Les millisecondes doivent contenir 1 à 3 chiffres.")
        ms = int(partie_ms.ljust(3, "0"))
    else:
        partie_temps = valeur
        ms = 0

    morceaux = partie_temps.split(":")
    if len(morceaux) not in (2, 3):
        raise ValueError("Utilise le format mm:ss ou h:mm:ss.")

    for morceau in morceaux:
        if not (morceau and morceau.isascii() and morceau.isdigit()):
            raise ValueError("Chaque partie du temps doit être un entier positif.")

    if len(morceaux) == 2:
        heures = 0
        minutes, secondes = int(morceaux[0]), int(morceaux[1])
    else:
        heures, minutes, secondes = int(morceaux[0]), int(morceaux[1]), int(morceaux[2])
        if minutes >= 60:
            raise ValueError("Les minutes doivent être inférieures à 60.")

    if secondes >= 60:
        raise ValueError("Les secondes doivent être inférieures à 60.")

    return ((heures * 60 + minutes) * 60 + secondes) * 1000 + ms


def format_duration(ms):
    """Formate une durée en millisecondes (entier >= 0) vers mm:ss ou h:mm:ss."""
    if ms is None or ms < 0:
        raise ValueError("La durée en millisecondes ne peut pas être négative.")

    total_secondes, reste_ms = divmod(int(ms), 1000)
    minutes, secondes = divmod(total_secondes, 60)
    heures, minutes = divmod(minutes, 60)

    if heures > 0:
        texte = f"{heures}:{minutes:02d}:{secondes:02d}"
    else:
        texte = f"{minutes:02d}:{secondes:02d}"

    if reste_ms > 0:
        texte += f".{reste_ms:03d}"
    return texte
