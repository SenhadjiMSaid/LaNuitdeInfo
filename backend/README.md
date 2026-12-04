# Backend — Museum of Humanity

API REST publique du musée numérique de la Nuit de l'Info 2026. Le catalogue métier est le fichier JSON `../data/museum_database.json` : il n'est pas importé dans SQLite. SQLite sert uniquement aux composants internes de Django.

## Démarrage sous Windows / VS Code

Ouvrir un terminal PowerShell dans ce dossier (`backend/`). Python 3.13 est utilisé dans l'environnement de développement actuel.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Si PowerShell bloque l'activation, utiliser directement `.\.venv\Scripts\python.exe` à la place de `python` dans les commandes ci-dessous. Modifier `.env` : remplacer `DJANGO_SECRET_KEY` par une clé secrète longue et aléatoire; conserver `DJANGO_DEBUG=True` uniquement en développement. Le fichier `.env` n'est pas suivi par Git. `MUSEUM_DATA_PATH` peut rester vide pour utiliser le JSON du dépôt, indépendamment du répertoire courant.

```powershell
python manage.py validate_museum_data
python manage.py check
python manage.py migrate
python manage.py test museum
python manage.py runserver 0.0.0.0:8000
```

Le serveur s'arrête avec `Ctrl+C`. Les migrations ne touchent pas le catalogue JSON. Si vous n'avez pas Python 3.13, utilisez un Python compatible avec les dépendances épinglées du fichier `requirements.txt`.

## Tester et intégrer

Dans le navigateur :

- `http://127.0.0.1:8000/api/health/` — disponibilité du catalogue.
- `http://127.0.0.1:8000/api/museum/` — données du musée et avertissement.
- `http://127.0.0.1:8000/api/achievements/?page_size=12` — première page.
- `http://127.0.0.1:8000/api/search/?q=energie` — recherche sans accents.
- `http://127.0.0.1:8000/api/docs/` — Swagger UI (CDN requis pour l'interface visuelle).
- `http://127.0.0.1:8000/api/schema/` — OpenAPI JSON, disponible même sans CDN.

Importer `docs/Museum_of_Humanity.postman_collection.json` dans Postman. Sa variable `base_url` vaut `http://127.0.0.1:8000` et peut être modifiée pour une IP locale. Voir `docs/API.md` pour toutes les routes, les paramètres, les erreurs, les statuts de réalité et la pagination.

Exemple Frontend minimal :

```javascript
const response = await fetch('http://127.0.0.1:8000/api/achievements/?page_size=12');
if (!response.ok) throw new Error(`Erreur API ${response.status}`);
const { results, next } = await response.json();
console.log(results, next);
```

Pour un Frontend sur un autre ordinateur du réseau local : ajouter l'adresse IP du PC Backend à `DJANGO_ALLOWED_HOSTS` (ex. `192.168.1.25`), ajouter l'origine exacte du Frontend à `CORS_ALLOWED_ORIGINS` (ex. `http://192.168.1.40:5173`), redémarrer le serveur et utiliser `http://192.168.1.25:8000/api/` comme base URL côté Frontend. `localhost` renvoie à l'ordinateur qui exécute le navigateur. Ouvrir le port 8000 dans le pare-feu Windows si les requêtes distantes ne passent pas. Le serveur de développement Django n'est pas destiné à une exposition publique.

Les champs `reality_status` et `reality_label` distinguent faits réels, recherches en cours et scénarios imaginés. `image_url` est `null` tant que les images ne sont pas ajoutées; `image_prompt` est préservé. Les visites guidées sont générées depuis les salles, à raison d'une estimation de trois minutes par étape.
