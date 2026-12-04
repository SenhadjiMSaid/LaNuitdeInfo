# API Museum of Humanity

Base locale : `http://127.0.0.1:8000/api/`. Toutes les routes sont publiques, en lecture (`GET`) uniquement. `POST`, `PUT`, `PATCH` et `DELETE` renvoient 405. Le catalogue est lu depuis `data/museum_database.json` sans conversion SQL ni modification.

## Routes

| Route | Réponse |
| --- | --- |
| `GET /api/` | Liens vers les routes principales |
| `GET /api/health/` | `{ "status": "ok", "data_available": true }` (200) ou `{ "status": "unavailable", "data_available": false }` (503) |
| `GET /api/museum/` | Objet musée, avec le `disclaimer` original |
| `GET /api/domains/` | Tableau de domaines, chacun avec `achievements_count` |
| `GET /api/domains/{domain_id}/` | Domaine individuel |
| `GET /api/domains/{domain_id}/achievements/` | Réalisations paginées du domaine |
| `GET /api/rooms/` | Tableau de salles triées par `order`, avec `achievements_count` |
| `GET /api/rooms/{room_id}/` | Salle individuelle |
| `GET /api/rooms/{room_id}/achievements/` | Réalisations paginées de la salle |
| `GET /api/achievements/` | Réalisations paginées et filtrables |
| `GET /api/achievements/{achievement_id}/` | Réalisation détaillée |
| `GET /api/achievements/random/` | Une réalisation tirée au hasard parmi les résultats filtrés ; 404 si aucun résultat |
| `GET /api/achievements/featured/` | Tableau déterministe : jusqu'à une réalisation par salle, répartie dans le temps |
| `GET /api/timeline/` | Tableau trié de `{year, count, achievements}` ; accepte les filtres |
| `GET /api/search/?q=robot` | Recherche globale paginée, insensible à la casse et aux accents |
| `GET /api/stats/` | Statistiques calculées sur le JSON courant |
| `GET /api/tours/` | Tableau des visites guidées |
| `GET /api/tours/{room_id}/` | Visite guidée d'une salle |
| `GET /api/schema/` | Schéma OpenAPI 3.0.3 (fichier `docs/openapi.json`) |
| `GET /api/docs/` | Swagger UI (ses ressources visuelles utilisent un CDN) |

## Paramètres

Les listes de réalisations, `random`, `featured`, la frise et la recherche acceptent `year`, `year_from`, `year_to`, `domain`, `room_id`, `reality_status`, `tag` et `search`. Toutes ces routes sauf la frise acceptent aussi `ordering`. Les listes de réalisations et la recherche acceptent en plus `page` et `page_size`. `year` et les bornes doivent être des entiers compris entre `museum.start_year` et `museum.end_year`; `year_from` ne peut pas dépasser `year_to`. Les identifiants de domaine et de salle doivent exister. `tag` cherche une étiquette entière, sans distinction d'accents ni de casse. `ordering` vaut `year`, `title`, `id`, `domain`, `room_id` ou `reality_status`, avec `-` devant pour décroissant (ex. `-year`). La recherche `q` est obligatoire sur `/api/search/` et privilégie titre, puis tags, description, autres champs. Un filtre valide sans résultat renvoie 200 et une liste vide.

Exemples :

```text
/api/achievements/?domain=health&year_from=2030&page_size=12
/api/achievements/?room_id=room-ocean&reality_status=future_scenario&ordering=-year
/api/achievements/random/?year=2034
/api/search/?q=energie
/api/timeline/?domain=health
```

Les listes paginées ont la forme suivante (`page_size` : 20 par défaut, 100 maximum) :

```json
{"count": 1, "next": null, "previous": null, "results": [{"id": "ach-001", "title": "Retour autour de la Lune", "year": 2026, "reality_status": "existing", "reality_label": "Fait réel", "image_url": null}]}
```

Chaque réalisation comprend aussi `domain`, `room_id`, `problem`, `description`, `solution`, `impact`, `real_world_inspiration`, `historical_perspective`, `tags`, `image_prompt` et `sources`. Les exemples ci-dessus sont abrégés; le schéma OpenAPI donne les champs complets. Les statistiques contiennent `total_achievements`, `total_rooms`, `total_domains`, les quatre regroupements `achievements_by_year`, `achievements_by_domain`, `achievements_by_room`, `achievements_by_reality_status`, ainsi que `earliest_year` et `latest_year`.

Une visite contient `id`, `title`, `description`, `room_id`, `total_steps`, `estimated_duration_minutes` et `steps`. Chaque étape comporte `step_order`, `achievement_id`, `title`, `year`, `description`, `historical_perspective`, `reality_status` et `reality_label`. Les étapes sont chronologiques; la durée est une **estimation** de 3 minutes par étape.

## Réalité, images et erreurs

`existing` → « Fait réel » ; `in_development` → « Inspiré de recherches en cours » ; `future_scenario` → « Scénario imaginé ». Le statut original, les sources et l'avertissement du musée sont conservés. Une projection n'est jamais présentée comme un fait.

`image_url` vaut `null` tant qu'aucune image n'est associée. Pour ajouter des images plus tard, stocker un fichier nommé par identifiant de réalisation (ex. `ach-001.webp`) dans un répertoire média servi par Django ou un hébergement de fichiers, puis adapter uniquement le calcul de `image_url` dans `AchievementSerializer` ; `image_prompt` et le JSON source restent inchangés.

Erreurs API : `400` (filtre, tri ou pagination invalides), `404` (identifiant inexistant), `405` (méthode interdite), `500` (erreur interne), `503` (catalogue absent/invalide). Format :

```json
{"error": {"code": "invalid_parameters", "message": "Paramètres invalides.", "details": {"year": "Année invalide."}}}
```

Les erreurs de chargement sont journalisées côté serveur; la réponse publique ne révèle ni chemin local ni traceback. L'endpoint `/api/health/` a son format spécifique, indiqué dans le tableau.

## Frontend et réseau local

CORS autorise par défaut `localhost` et `127.0.0.1` sur les ports 3000 et 5173. Ajouter d'autres origines **complètes** dans `CORS_ALLOWED_ORIGINS`, séparées par des virgules (ex. `http://192.168.1.40:5173`). Ne pas activer CORS pour toutes les origines. Pour un autre ordinateur, lancer `python manage.py runserver 0.0.0.0:8000`, ajouter l'IP locale du PC Backend à `DJANGO_ALLOWED_HOSTS`, puis transmettre `http://<IP_DU_PC_BACKEND>:8000/api/`. `localhost` désigne toujours la machine qui ouvre le navigateur, et non le PC Backend distant. Autoriser le port 8000 dans le pare-feu si nécessaire.

La collection `docs/Museum_of_Humanity.postman_collection.json` est importable dans Postman avec `base_url` initialisé à `http://127.0.0.1:8000`. Le schéma `/api/schema/` est aussi importable dans Swagger Editor ou Postman sans dépendance au CDN de la page Swagger UI.
