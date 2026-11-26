# Tests documentés — RunNote & CutSheet

Ce document présente la stratégie de tests du projet ainsi que les scénarios de tests fonctionnels couvrant les besoins du cahier des charges (`RN-01` à `RN-08`, `SR-01` à `SR-06`, `EM-01` à `EM-06`, `EX-01` à `EX-04`, `GN-01`), les règles de gestion (`RG-01` à `RG-11`) et les exigences non fonctionnelles.

---

## 1. Tests automatisés (`pytest`)

Commande d'exécution depuis la racine du projet (avec l'environnement virtuel activé) :

```powershell
pytest -v
```

| Fichier de tests | Rôle couvert | Nombre de cas |
|---|---|---:|
| `tests/test_app.py` | Page d'accueil, erreur `404`, erreur `500`, performance avec 1 000 fiches, script `seed_demo.py` | 6 |
| `tests/test_schema.py` | Existence des 5 tables, `PRAGMA foreign_keys`, contraintes SQL (`CHECK`, `UNIQUE`, `CASCADE`, `SET NULL`) | 10 |
| `tests/test_utils.py` | Conversion `parse_duration` (valides/invalides), `format_duration` et allers-retours | 25 |
| `tests/test_notes.py` | CRUD fiches de route, tags normalisés/rapides, recherche, filtres, XSS | 12 |
| `tests/test_runs.py` | CRUD runs, date du jour par défaut, stats (`RG-04` hors `Reset`), filtres, tri, XSS | 10 |
| `tests/test_markers.py` | CRUD marqueurs, tri par timecode, lien run facultatif (`SET NULL`), statut rapide, filtres, XSS | 10 |
| `tests/test_export.py` | Page export, JSON fiches/marqueurs/runs (dont base vide `[]`), export Markdown | 6 |
| **Total** | | **79** |

Résultat observé après la dernière modification : **79 passed**.

---

## 2. Scénarios de tests fonctionnels

| ID | Module / Règle | Scénario et étapes | Résultat attendu | Statut (vérifié) |
|---|---|---|---|---|
| **TF-01** | Socle (`GN-01`) | Ouvrir `/` et vérifier le menu commun ainsi que les compteurs des 3 modules. | Code HTTP `200`, compteurs affichés à `0` sur base vide, liens actifs vers les 4 modules. | **Réussi** (`test_app.py`) |
| **TF-02** | `RouteNotes` (`RN-01`, `RN-02`, `RG-10`) | Créer une fiche via `/notes/new` avec titre, catégorie, contenu et tags `" Craft, End , craft , "`. | Redirection vers `/notes`, fiche affichée, tags enregistrés en minuscules sans doublon (`craft`, `end`). | **Réussi** (`test_notes.py`) |
| **TF-03** | `RouteNotes` (`RG-01`) | Soumettre `/notes/new` avec un titre vide (`"   "`) tout en ayant rempli les autres champs. | Refus (code `400`), message d'erreur en français, aucune insertion en base, autres saisies conservées dans le formulaire. | **Réussi** (`test_notes.py`) |
| **TF-04** | `RouteNotes` (`RN-03`, `RN-04`, `RG-11`) | Consulter `/notes/<id>`, modifier la fiche via `/notes/<id>/edit`, puis tester un identifiant inexistant (`/notes/999`). | Modification enregistrée, `updated_at` mis à jour (`created_at` inchangé), erreur `404` sur `/notes/999`. | **Réussi** (`test_notes.py`) |
| **TF-05** | `RouteNotes` (`RN-06`, `RN-07`, `RN-08`) | Rechercher par mot-clé (`?q=`), filtrer par catégorie/tag (`?category=`, `?tag=`), puis ajouter/retirer un tag depuis le détail. | Seules les fiches correspondantes s'affichent ; ajout/retrait met à jour les liens sans supprimer les tags globaux. | **Réussi** (`test_notes.py`) |
| **TF-06** | `RouteNotes` (`RN-05`, `RG-08`) | Tenter `GET /notes/<id>/delete`, puis envoyer `POST /notes/<id>/delete`. | Requête `GET` refusée (`405`) ; `POST` supprime la fiche et ses liens `route_note_tags`. | **Réussi** (`test_notes.py`) |
| **TF-07** | `SessionRuns` (`SR-01`, `RG-03`) | Ouvrir `/runs/new`, vérifier la date du jour pré-remplie, puis enregistrer une run valide (`12:34.500`, statut `PB`). | Date du jour présente par défaut ; durée convertie en `754500` ms en base ; redirection vers `/runs`. | **Réussi** (`test_runs.py`) |
| **TF-08** | `SessionRuns` (`RG-02`, `RG-03`, `RG-09`) | Soumettre `/runs/new` avec date invalide, catégorie vide, temps négatif (`-05:00`) et statut inconnu. | Code `400`, messages d'erreur explicites en français, aucune insertion, notes saisies conservées. | **Réussi** (`test_runs.py`) |
| **TF-09** | `SessionRuns` (`SR-02`, `SR-05`, `RG-04`) | Enregistrer 4 runs dont une `RESET` très rapide (`05:00`) et une `PB` (`11:45`) dans la même catégorie `Any%`. | Liste triée de la plus récente à la plus ancienne ; répartition correcte (50 % / 25 % / 25 %) ; meilleur temps `Any%` = `11:45` (et non `05:00`). | **Réussi** (`test_runs.py`) |
| **TF-10** | `SessionRuns` (`SR-03`, `SR-04`, `SR-06`) | Filtrer `/runs` par statut et catégorie, modifier une run, puis la supprimer en `POST`. | Filtres exacts, modification appliquée, `GET /delete` bloqué (`405`), `POST /delete` supprime la run. | **Réussi** (`test_runs.py`) |
| **TF-11** | `EditMarkers` (`EM-01`, `EM-02`, `RG-05`, `RG-07`) | Créer 3 marqueurs dans le désordre (`10:00`, `01:30`, `05:45`) pour un même projet vidéo sans toucher au statut par défaut. | Statut par défaut `A_FAIRE` ; liste triée par timecode croissant (`01:30`, `05:45`, `10:00`). | **Réussi** (`test_markers.py`) |
| **TF-12** | `EditMarkers` (`RG-06`) | Rattacher un marqueur à une run existante, puis supprimer cette run. | Le marqueur reste présent dans `/markers` et sa colonne `run_id` repasse à `NULL` (`ON DELETE SET NULL`). | **Réussi** (`test_markers.py`) |
| **TF-13** | `EditMarkers` (`EM-03`, `EM-04`, `EM-05`, `EM-06`) | Changer rapidement le statut d'un marqueur depuis la liste, filtrer par projet/statut/type, modifier puis supprimer en `POST`. | Statut mis à jour en 1 action, filtres exacts, suppression `GET` refusée (`405`). | **Réussi** (`test_markers.py`) |
| **TF-14** | `Export` (`EX-01` à `EX-04`) | Appeler `/export/notes.json`, `/export/markers.json`, `/export/runs.json` sur base vide, puis avec des données complètes + `/export/cutsheet.md`. | En-tête `Content-Disposition: attachment` ; listes vides `[]` sur base vide ; données complètes (tags inclus) et Markdown structuré. | **Réussi** (`test_export.py`) |
| **TF-15** | Sécurité & Fiabilité | Injecter `<script>alert(1)</script>` dans des saisies, appeler une URL inconnue et déclencher une erreur interne. | HTML échappé (`&lt;script&gt;`), pages d'erreur `404` et `500` propres en français. | **Réussi** (`test_app.py`, `test_notes.py`, `test_runs.py`, `test_markers.py`) |
| **TF-16** | Performance | Insérer 1 000 fiches de route puis appeler `/notes` et `/notes?q=numero+500`. | Chaque page s'affiche en moins de 1 seconde. | **Réussi** (`test_app.py`) |
