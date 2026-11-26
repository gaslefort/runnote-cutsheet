"""Tests de l'application : pages principales et pages d'erreur."""


def test_page_accueil_repond(client):
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "RunNote" in reponse.get_data(as_text=True)


def test_accueil_affiche_les_trois_modules(client):
    texte = client.get("/").get_data(as_text=True)
    assert "Fiches de route" in texte
    assert "Runs" in texte
    assert "Marqueurs de montage" in texte


def test_page_inconnue_renvoie_404(client):
    reponse = client.get("/cette-page-n-existe-pas")
    assert reponse.status_code == 404
    assert "Page introuvable" in reponse.get_data(as_text=True)
