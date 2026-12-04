# Musée 2046 — serveur MCP (défi « IA qu'à demander »)

Un assistant IA (Claude, ChatGPT, Cursor, Copilot, un modèle local…) visite le **Musée 2046**
et agit dessus grâce à **8 tools MCP** : chercher, consulter, comparer, explorer les liens entre
réalisations, créer une visite sur mesure ou un quiz, proposer une réalisation, corriger une fiche.

Le serveur MCP est branché sur le backend Django du site : il ne passe que par l'API REST
(`/api/mcp/`), qui valide, enregistre et modère. Le site lit le même contenu
(`GET /api/mcp/exhibition/`, au format de [`musee-2046/frontend/src/data/expositions.json`](../musee-2046/frontend/src/data/expositions.json)).
Aucune clé d'API d'IA n'est nécessaire : l'assistant est le client.

```
Assistant IA ──MCP (stdio | HTTP)──> mcp_server/server.py ──HTTPX──> Django /api/mcp/ ──> SQLite
                                                                         ▲
                                         Site web (React) ───────────────┘  /api/mcp/exhibition/
```

| Où | Quoi |
|---|---|
| [`mcp_server/`](mcp_server) (ce dossier) | Le serveur MCP : `server.py`, schémas, confirmation, client HTTPX, test de bout en bout `check_mcp.py` |
| [`musee-2046/backend/MCP/`](../musee-2046/backend/MCP) | L'API Django qu'il appelle (`/api/mcp/`) : modèles, validation, modération, 46 tests, déploiement |
| [`demo/2-mcp.md`](../demo/2-mcp.md) | Script de la vidéo de démonstration |

**Vidéo de démonstration** : voir le [README général](../README.md#vidéos-de-démonstration).

## Serveur en ligne

| | |
|---|---|
| Site du musée | `https://musee2046-mcp.onrender.com/` |
| Endpoint MCP | `https://musee2046-mcp.onrender.com/mcp` |
| Jeton de test | communiqué avec le rendu (`?key=<jeton>` ou `Authorization: Bearer <jeton>`) |
| API Django | `https://musee2046-mcp.onrender.com/api/mcp/` |
| Modération (admin) | `https://musee2046-mcp.onrender.com/admin/` |

Hébergé sur Render (HTTPS) : le site, Django et le serveur MCP sur une seule adresse. La base est reconstruite
depuis le catalogue JSON à chaque démarrage ; les visites et propositions créées en ligne sont donc
remises à zéro lors d'un redéploiement.

## Lancer en local (5 minutes)

Depuis le dossier `musee-2046/backend/`, avec Python 3.11+ :

```bash
pip install -r requirements.txt -r MCP/requirements.txt
python manage.py migrate --settings=MCP.django_settings
python manage.py load_museum --settings=MCP.django_settings      # 55 réalisations + images
python manage.py createsuperuser --settings=MCP.django_settings  # pour modérer
python manage.py runserver 127.0.0.1:8000 --settings=MCP.django_settings
```

Laissez Django tourner. Dans un second terminal, vérifiez tout de bout en bout :

```bash
cd ../../defi-mcp/mcp_server
python check_mcp.py                   # un vrai client MCP appelle les 8 tools
python check_mcp.py --elicit accept   # même chose avec la fenêtre de confirmation
```

`--settings=MCP.django_settings` sert l'API de l'équipe (`/api/`) **et** celle du MCP (`/api/mcp/`).

## Brancher un client MCP

Remplacez `<dépôt>` par le chemin absolu du dépôt et `python` par l'interpréteur
où les dépendances sont installées. Django doit tourner.

**Claude Desktop** : *Paramètres → Développeur → Modifier la config* (`claude_desktop_config.json`),
puis quittez complètement Claude et relancez-le.
```json
{
  "mcpServers": {
    "musee-2046": {
      "command": "python",
      "args": ["<dépôt>/defi-mcp/mcp_server/server.py"]
    }
  }
}
```

**Cursor** (`.cursor/mcp.json`) : même bloc `mcpServers` que ci-dessus, ou en HTTP :
```json
{ "mcpServers": { "musee-2046": { "url": "https://<serveur>/mcp?key=<jeton>" } } }
```

**VS Code / GitHub Copilot** (`.vscode/mcp.json`) :
```json
{ "servers": { "musee-2046": { "type": "http", "url": "https://<serveur>/mcp?key=<jeton>" } } }
```

**Claude (web / desktop), connecteur personnalisé** : *Personnaliser → Connecteurs → Ajouter un
connecteur personnalisé*, URL `https://<serveur>/mcp?key=<jeton>`.

**MCP Inspector** (pour tester à la main) :
```bash
npx -y @modelcontextprotocol/inspector python <dépôt>/defi-mcp/mcp_server/server.py
```

**Serveur HTTP en local** : `python server.py --transport http` sert `http://127.0.0.1:8001/mcp`.

## Les 8 tools

| Tool | Type | Ce qu'il fait |
|---|---|---|
| `search_achievements` | lecture | Mots-clés (sans accents, classés : titre > tags > textes) + filtres tags, domaines, salles, années, statut de réalité ; pagination, tri, facettes, liste des filtres valides |
| `get_achievement` | lecture | Fiche complète (problème, solution, impact, inspiration réelle, sources, statut) + réalisations liées avec la raison du lien |
| `compare_achievements` | lecture | 2 à 6 réalisations en tableau (null si la donnée manque), points communs, liens, remarques factuelles. Aucun chiffre inventé |
| `explore_connections` | lecture | Graphe de connaissances : nœuds, liens typés avec explication et preuve, `explicit` (lus dans les données) ou `inferred` (déduits du texte), filtres, parcours |
| `create_personalized_visit` | écriture | Parcours selon intérêts, temps, public, niveau, domaines ; étapes ordonnées avec durées et raisons ; lien de partage + lien d'édition |
| `create_educational_activity` | écriture | Quiz écrit par l'assistant, vérifié par Django (chaque question s'appuie sur une fiche et ses sources) ; lien de partage, correction et score |
| `propose_achievement` | écriture, **confirmée** | Proposition au format du musée ; validation, détection de doublons, aperçu, confirmation de l'utilisateur ; enregistrée **en attente** |
| `contribute_evidence` | écriture, **confirmée** | Source, correction, mise à jour ou changement de statut ; l'original est conservé à part ; enregistrée **en attente** |

Exemples de demandes :
- « Quelles réalisations réelles concernent l'espace ? »
- « Compare ach-001, ach-028 et ach-045 dans un tableau. »
- « Avec quoi l'IA du dépistage du cancer est-elle liée, dans d'autres domaines ? »
- « Prépare une visite de 45 minutes pour une famille qui aime l'espace et l'océan. »
- « Crée un quiz facile de 3 questions pour des collégiens sur la mission Artemis II. »
- « Je propose une réalisation : en 2038, des fermes verticales nourrissent Lagos. »

**Statut de réalité.** Chaque fiche est `existing` (fait réel et sourcé), `in_development`
(recherche réelle, issue imaginée) ou `future_scenario` (fiction). Il est conservé partout
(`reality_status`, `reality_label`, `is_imagined`) et les instructions du serveur demandent à
l'assistant de toujours le dire.

## Sécurité

| Risque | Protection |
|---|---|
| Publication par l'IA | Propositions et corrections restent **en attente** ; seul un compte staff les publie (admin ou API). Le jeton du serveur MCP ne peut **jamais** approuver. Une correction est refusée si la fiche a changé depuis. |
| Action sans accord | Les 2 tools qui modifient le musée demandent confirmation : fenêtre de dialogue si le client le permet, sinon aperçu + jeton lié aux arguments exacts, valable 10 à 20 minutes. |
| Accès non autorisé | Écritures authentifiées (`MUSEUM_API_TOKEN`). Serveur HTTP public protégé par jeton (`MCP_HTTP_TOKEN`) et contre le DNS rebinding. **En ligne, Django et le serveur MCP refusent de démarrer** sans secrets réels (les valeurs de développement sont rejetées, DEBUG est forcé à off). |
| Injection de prompt | Textes soumis nettoyés : HTML, liens et images Markdown (fuite de données) et formules d'ordres à l'IA (français, anglais, lettres grecques ou cyrilliques déguisées) refusés. Le contenu en attente n'est jamais renvoyé par les tools de lecture ; les instructions du serveur disent que les textes renvoyés sont des données, pas des ordres. Ce filtre reste une défense en profondeur : la vraie barrière est la modération humaine. |
| Données invalides | Identifiants, années 2026–2046, domaines, salles, longueurs, URL, doublons, sources des quiz (doivent venir de la fiche). Un statut `existing` exige des sources. |
| Abus | Limites d'écriture : 60/h par visiteur (`MUSEUM_WRITE_RATE`), 1000/h pour le service MCP (`MUSEUM_SERVICE_WRITE_RATE`), 20 visites/h par adresse IP depuis le formulaire du site (`MUSEUM_VISIT_RATE`). L'en-tête `X-Forwarded-For` n'est cru que derrière un proxy déclaré (`MUSEUM_NUM_PROXIES`). |
| Données personnelles | Le nom d'un contributeur et le brouillon d'une proposition ne sont visibles que du staff et du service MCP ; le public ne voit que le statut. |

Limite connue : sans fenêtre de dialogue, c'est l'assistant qui transmet le « oui » de
l'utilisateur. Un assistant manipulé pourrait confirmer seul ; la modération humaine empêche
alors toute publication.

## Déployer

Variables d'environnement (dans `musee-2046/backend/.env` ou l'hébergeur) :

| Variable | Rôle |
|---|---|
| `DJANGO_ALLOWED_HOSTS` | Nom(s) public(s), ex. `musee.example.org`. Un nom public active le mode production. |
| `DJANGO_SECRET_KEY` | Secret aléatoire, 40 caractères minimum |
| `MUSEUM_API_TOKEN` | Secret partagé Django ↔ serveur MCP, 24 caractères minimum |
| `MCP_HTTP_TOKEN` | Jeton que les clients MCP envoient (`?key=` ou `Bearer`) |
| `MUSEUM_FRONTEND_URL` | Adresse du site, pour les liens (défaut : la même adresse en ligne, `http://localhost:8080` en local) |
| `MUSEUM_NUM_PROXIES` | `1` derrière un proxy ou un tunnel HTTPS |
| `MUSEUM_CORS_ORIGIN_REGEXES` | Origines navigateur autorisées en plus (regex séparées par des virgules), ex. `^https://([a-z0-9-]+\.)*lovable\.app$` |

Générer un secret : `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

```bash
python manage.py runserver 127.0.0.1:8000 --settings=MCP.django_settings      # ou gunicorn
python ../../defi-mcp/mcp_server/server.py --transport http --allowed-host <nom-public>   # exige MCP_HTTP_TOKEN
```
Puis exposez le port 8001 en HTTPS sur le port standard (tunnel ou proxy) et donnez
`https://<nom-public>/mcp` aux clients.

### Sur Render (une seule adresse)

[`musee-2046/backend/MCP/deploy/asgi.py`](../musee-2046/backend/MCP/deploy/asgi.py) sert tout sur un seul port :
`/mcp` (serveur MCP, jeton exigé), `/static/`, Django sous `/api/` et `/admin/`, et **le site** pour le reste
(build statique dans `deploy/site/`, refait avec `bash musee-2046/backend/MCP/deploy/build_site.sh`).
Le serveur MCP appelle toujours Django en HTTP, dans le même processus.

Créez un **Web Service** depuis le dépôt GitHub, avec :

| Réglage | Valeur |
|---|---|
| Runtime | Python 3 |
| Build Command | `pip install -r musee-2046/backend/requirements.txt -r musee-2046/backend/MCP/requirements.txt` |
| Start Command | `bash musee-2046/backend/MCP/deploy/render_start.sh` |
| Health Check Path | `/api/mcp/exhibition/` |

Variables : `PYTHON_VERSION=3.11.11`, `DJANGO_SECRET_KEY`, `MUSEUM_API_TOKEN`, `MCP_HTTP_TOKEN`,
`MUSEUM_NUM_PROXIES=1`, et pour la modération `DJANGO_SUPERUSER_USERNAME` / `DJANGO_SUPERUSER_PASSWORD`.
`DJANGO_ALLOWED_HOSTS` est déduit de `RENDER_EXTERNAL_HOSTNAME`. Le script applique les migrations
et recharge le catalogue à chaque démarrage. Sur l'offre gratuite, le service s'endort après 15 min
sans trafic : un ping toutes les 10 min (ex. cron-job.org sur `/api/mcp/exhibition/`) le garde éveillé.

## API REST (`/api/mcp/`)

Erreurs : `{"error": "...", "fields": {...}}`. Les créations acceptent `?dry_run=1` (aperçu,
rien n'est enregistré). Les listes acceptent `a,b` ou des clés répétées.

| Méthode | Chemin | Accès |
|---|---|---|
| GET | `exhibition/` (tout le musée au format du site) · `overview/` · `achievements/` · `achievements/<id>/` · `achievements/compare/?ids=` · `graph/` | public |
| POST | `visits/` | public (formulaire « Composer ma visite » du site), limité par adresse IP |
| POST | `activities/` · `proposals/` · `achievements/<id>/contributions/` | jeton de service ou utilisateur connecté |
| GET | `visits/<uuid>/` · `activities/<uuid>/` | public (identifiant impossible à deviner) |
| GET | `proposals/<uuid>/` · `contributions/<uuid>/` | public : statut seul ; staff et service : tout |
| PATCH, DELETE | `visits/<uuid>/` · `visits/<uuid>/stops/<id>/` | en-tête `X-Edit-Key` |
| POST | `visits/<uuid>/stops/` · `visits/<uuid>/reorder/` (`{"stop_ids": [...]}`) | `X-Edit-Key` |
| PUT, DELETE | `activities/<uuid>/` · GET `?include_answers=1` | `X-Edit-Key` |
| POST | `activities/<uuid>/submit/` (`{"answers": [{"question_id", "selected": [i]}]}`) → score | public |
| GET | `proposals/?status=` · `contributions/?status=` | staff |
| POST | `proposals/<uuid>/approve|reject/` · `contributions/<uuid>/approve|reject/` | staff |

Liens vers le site : `MUSEUM_FRONTEND_ROUTES` dans `django_settings.py` (`/expo/<id>`,
`/salle/<id>`, `/visite/<id>`, `/quiz/<id>`, et `?cle=<clé>` pour l'édition).

## Organisation

| Dossier | Contenu |
|---|---|
| `defi-mcp/mcp_server/` | Serveur MCP (`server.py`), schémas typés, confirmation, client HTTPX, test de bout en bout `check_mcp.py` |
| `musee-2046/backend/MCP/museum_api/` | App Django : modèles, migrations, validation, services (recherche, graphe, visites, quiz, contributions), vues, admin, 46 tests |
| `musee-2046/backend/MCP/data/museum_database.json` | Jeu de données d'origine, lu seulement. `data/mcp.sqlite3` est la base (non versionnée) |
| `musee-2046/backend/MCP/deploy/` | Hébergement sur une seule adresse : `asgi.py` (site + Django + MCP), `render_start.sh`, `build_site.sh`, `site/` |
| `musee-2046/backend/MCP/MCP_test/` | Preuve de concept initiale, conservée à part |

Tests (depuis `musee-2046/backend/`) : `python manage.py test MCP.museum_api --settings=MCP.django_settings`.

Intégration avec le reste du backend : `django_settings.py` et `django_urls.py` étendent la
configuration de l'équipe sans la modifier. Pour fusionner : ajouter `"MCP.museum_api"` aux
`INSTALLED_APPS`, reprendre les réglages `MUSEUM_*` et `REST_FRAMEWORK`, et inclure
`MCP.museum_api.urls` sous `api/mcp/` dans `config/urls.py`. DocAgent / Info ou intox se
brancheront dans `museum_api/services/verification.py` (leurs rapports aident les modérateurs,
ils n'approuvent jamais rien).
