"""Tests du module RouteNotes (fiches de route, tags et recherche)."""


def test_liste_fiches_vide(client):
    reponse = client.get("/notes")
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Fiches de route" in texte
    assert "Aucune fiche de route pour le moment" in texte


def test_creer_fiche_valide_normalise_tags(client, conn):  # RN-01, RN-02, RG-10
    reponse = client.post(
        "/notes/new",
        data={
            "title": "Route Any% Début",
            "category": "Any%",
            "tags": " Craft, End , craft , ",
            "content": "Prendre le bois puis forger la pioche.",
        },
        follow_redirects=True,
    )
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Fiche de route créée avec succès." in texte
    assert "Route Any% Début" in texte
    assert "craft" in texte
    assert "end" in texte

    # Vérifie en base que les tags sont en minuscules et sans doublon (RG-10)
    tags = [r["name"] for r in conn.execute("SELECT name FROM tags ORDER BY name").fetchall()]
    assert tags == ["craft", "end"]

    # Vérifie que le compteur sur l'accueil s'est bien mis à jour
    accueil = client.get("/").get_data(as_text=True)
    assert '<p class="display-6 mb-2">1</p>' in accueil


def test_creer_fiche_titre_vide_refuse_et_conserve_saisies(client, conn):  # RG-01
    reponse = client.post(
        "/notes/new",
        data={
            "title": "   ",
            "category": "100%",
            "tags": "boss, skip",
            "content": "Texte à ne pas perdre",
        },
    )
    assert reponse.status_code == 400
    texte = reponse.get_data(as_text=True)
    assert "Le titre de la fiche est obligatoire." in texte
    assert "100%" in texte
    assert "boss, skip" in texte
    assert "Texte à ne pas perdre" in texte

    nb_fiches = conn.execute("SELECT COUNT(*) FROM route_notes").fetchone()[0]
    assert nb_fiches == 0


def test_detail_fiche_et_404_si_inexistante(client, conn):  # RN-03
    fiche_id = conn.execute(
        "INSERT INTO route_notes (title, category, content) VALUES (?, ?, ?)",
        ("Stratégie Château", "Any%", "Ligne 1\nLigne 2"),
    ).lastrowid
    conn.commit()

    reponse = client.get(f"/notes/{fiche_id}")
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Stratégie Château" in texte
    assert "Any%" in texte
    assert "Ligne 1" in texte

    inconnu = client.get("/notes/999")
    assert inconnu.status_code == 404


def test_modifier_fiche_met_a_jour_date_et_tags(client, conn):  # RN-04, RG-11
    fiche_id = conn.execute(
        "INSERT INTO route_notes (title, category, content, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            "Ancien titre",
            "Any%",
            "Ancien contenu",
            "2026-01-01 00:00:00",
            "2026-01-01 00:00:00",
        ),
    ).lastrowid
    conn.commit()

    reponse = client.post(
        f"/notes/{fiche_id}/edit",
        data={
            "title": "Nouveau titre",
            "category": "All Bosses",
            "tags": "Boss, Phase2",
            "content": "Nouveau contenu",
        },
        follow_redirects=True,
    )
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    assert "Fiche de route modifiée." in texte
    assert "Nouveau titre" in texte
    assert "All Bosses" in texte
    assert "boss" in texte
    assert "phase2" in texte

    ligne = conn.execute(
        "SELECT title, created_at, updated_at FROM route_notes WHERE id = ?", (fiche_id,)
    ).fetchone()
    assert ligne["title"] == "Nouveau titre"
    assert ligne["created_at"] == "2026-01-01 00:00:00"
    assert ligne["updated_at"] != "2026-01-01 00:00:00"
    assert client.get("/notes/999/edit").status_code == 404


def test_modifier_fiche_titre_vide_refuse(client, conn):  # RG-01
    fiche_id = conn.execute(
        "INSERT INTO route_notes (title) VALUES (?)", ("Titre conservé",)
    ).lastrowid
    conn.commit()

    reponse = client.post(
        f"/notes/{fiche_id}/edit",
        data={"title": "", "category": "Any%", "tags": "", "content": "Essai"},
    )
    assert reponse.status_code == 400
    texte = reponse.get_data(as_text=True)
    assert "Le titre de la fiche est obligatoire." in texte
    assert "Essai" in texte

    ligne = conn.execute(
        "SELECT title FROM route_notes WHERE id = ?", (fiche_id,)
    ).fetchone()
    assert ligne["title"] == "Titre conservé"


def test_supprimer_fiche_en_post_et_refus_en_get(client, conn):  # RN-05, RG-08
    client.post(
        "/notes/new",
        data={"title": "Fiche à supprimer", "tags": "craft"},
    )
    fiche_id = conn.execute("SELECT id FROM route_notes").fetchone()["id"]

    # Une simple requête GET ne doit jamais supprimer
    reponse_get = client.get(f"/notes/{fiche_id}/delete")
    assert reponse_get.status_code == 405

    # Suppression valide en POST
    reponse_post = client.post(f"/notes/{fiche_id}/delete", follow_redirects=True)
    assert reponse_post.status_code == 200
    assert "supprimée." in reponse_post.get_data(as_text=True)

    assert conn.execute("SELECT COUNT(*) FROM route_notes").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM route_note_tags").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM tags").fetchone()[0] == 1

    # Supprimer une fiche inexistante renvoie 404
    assert client.post("/notes/999/delete").status_code == 404


def test_rechercher_fiche_titre_et_contenu(client):  # RN-06
    client.post(
        "/notes/new",
        data={"title": "Route Forteresse", "content": "Prendre les potions"},
    )
    client.post(
        "/notes/new",
        data={"title": "Stratégie Dragon", "content": "Utiliser le grappin"},
    )

    par_titre = client.get("/notes?q=forteresse").get_data(as_text=True)
    assert "Route Forteresse" in par_titre
    assert "Stratégie Dragon" not in par_titre

    par_contenu = client.get("/notes?q=grappin").get_data(as_text=True)
    assert "Stratégie Dragon" in par_contenu
    assert "Route Forteresse" not in par_contenu

    aucun = client.get("/notes?q=introuvable").get_data(as_text=True)
    assert "Aucune fiche ne correspond à votre recherche" in aucun


def test_echappement_xss_dans_fiche(client):
    client.post(
        "/notes/new",
        data={"title": "<script>alert(1)</script>", "content": "<b>gras</b>"},
    )
    liste = client.get("/notes").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in liste
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in liste


def test_menu_fiches_active(client):  # GN-01
    accueil = client.get("/").get_data(as_text=True)
    assert 'href="/notes"' in accueil


def test_ajouter_et_retirer_tags_sur_fiche_existante(client, conn):  # RN-07, RG-10, RG-11
    fiche_id = conn.execute(
        "INSERT INTO route_notes (title, created_at, updated_at) VALUES (?, ?, ?)",
        ("Fiche Tags", "2026-01-01 00:00:00", "2026-01-01 00:00:00"),
    ).lastrowid
    conn.commit()

    # Ajout rapide de deux tags (avec majuscules et doublon)
    ajout = client.post(
        f"/notes/{fiche_id}/tags/add",
        data={"tags": "Skip, Craft, skip"},
        follow_redirects=True,
    )
    assert ajout.status_code == 200
    texte = ajout.get_data(as_text=True)
    assert "Tag(s) ajouté(s)." in texte
    assert "skip" in texte
    assert "craft" in texte

    # updated_at a bien été mis à jour
    updated = conn.execute(
        "SELECT updated_at FROM route_notes WHERE id = ?", (fiche_id,)
    ).fetchone()["updated_at"]
    assert updated != "2026-01-01 00:00:00"

    # Retrait d'un seul tag
    retrait = client.post(
        f"/notes/{fiche_id}/tags/remove",
        data={"tag": "skip"},
        follow_redirects=True,
    )
    assert retrait.status_code == 200
    assert "Tag « skip » retiré." in retrait.get_data(as_text=True)

    restants = [
        r["name"]
        for r in conn.execute(
            "SELECT t.name FROM route_note_tags rnt "
            "JOIN tags t ON t.id = rnt.tag_id "
            "WHERE rnt.route_note_id = ?",
            (fiche_id,),
        ).fetchall()
    ]
    assert restants == ["craft"]

    # Ajout vide -> message d'avertissement, aucune erreur
    vide = client.post(
        f"/notes/{fiche_id}/tags/add", data={"tags": "   "}, follow_redirects=True
    )
    assert vide.status_code == 200
    assert "Saisis au moins un tag" in vide.get_data(as_text=True)


def test_filtrer_fiches_par_categorie_et_tag(client):  # RN-08
    client.post(
        "/notes/new",
        data={"title": "Route Chapitre 1", "category": "Any%", "tags": "craft, debut"},
    )
    client.post(
        "/notes/new",
        data={"title": "Route Bonus", "category": "100%", "tags": "craft, secret"},
    )
    client.post(
        "/notes/new",
        data={"title": "Boss Final", "category": "Any%", "tags": "boss"},
    )

    # Filtre par catégorie
    par_cat = client.get("/notes?category=Any%25").get_data(as_text=True)
    assert "Route Chapitre 1" in par_cat
    assert "Boss Final" in par_cat
    assert "Route Bonus" not in par_cat

    # Filtre par tag
    par_tag = client.get("/notes?tag=craft").get_data(as_text=True)
    assert "Route Chapitre 1" in par_tag
    assert "Route Bonus" in par_tag
    assert "Boss Final" not in par_tag

    # Filtre combiné catégorie + tag
    combine = client.get("/notes?category=Any%25&tag=craft").get_data(as_text=True)
    assert "Route Chapitre 1" in combine
    assert "Route Bonus" not in combine
    assert "Boss Final" not in combine
