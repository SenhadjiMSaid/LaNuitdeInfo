# Musée 2046 — Souvenirs du futur (sujet national)

2046. Une intelligence artificielle nous projette dans ses archives : vingt ans de réussites humaines,
de 2026 à 2046, réparties en **8 salles** et **55 fiches**. Chaque fiche dit clairement si elle décrit un
fait réel de 2026, une recherche en cours ou un **scénario imaginé**, avec ses sources.

**En ligne : [musee2046-mcp.onrender.com](https://musee2046-mcp.onrender.com/)** (offre gratuite : le
premier chargement peut prendre une minute si le service dormait).

## Ce que le visiteur peut faire

| Page | |
|---|---|
| **Le hall** (`/`) | Intro animée « tunnel du temps », hall en 3D (Three.js) ou en mode simple, frise du temps 2026–2046, filtre réel / imaginé |
| **Une salle** (`/salle/<id>`) | Les réussites de la salle, en 3D ou en grille |
| **Une fiche** (`/expo/<id>`) | Problème, solution, impact, inspiration réelle, sources, regard depuis 2046 ; navigation précédente / suivante |
| **Composer ma visite** (`/parcours`) | Temps, public, niveau, domaines, sujets : le musée compose un parcours salle par salle, modifiable (durées, notes, ordre) |
| **Une visite** (`/visite/<id>`) | Le parcours, à suivre étape par étape depuis les fiches (« Étape suivante ») |
| **Un quiz** (`/quiz/<id>`) | Quiz sourcé, corrigé par le serveur, avec liens vers les fiches |
| **Vos parcours** (`/parcours`) | Les visites et quiz ouverts sur cet appareil |

Accessibilité : mode simple sans 3D (automatique si l'appareil ne gère pas WebGL ou demande moins
d’animations), texte agrandi, navigation au clavier.

Les visites et quiz peuvent aussi être créés par un assistant IA : voir le défi [`../defi-mcp/`](../defi-mcp).

## Organisation

| Dossier | Contenu |
|---|---|
| [`frontend/`](frontend) | Le site : React 19, TanStack Start/Router, Tailwind v4, Three.js (React Three Fiber), Framer Motion. Contenu de départ `src/data/expositions.json`, remplacé dans le navigateur par le musée vivant de l'API |
| [`backend/`](backend) | Django 5 + DRF. `museum/` : l'API publique du catalogue (`/api/`, [guide](backend/README.md), [routes](backend/docs/API.md), OpenAPI et Postman dans `backend/docs/`). `MCP/` : l'API du musée vivant (`/api/mcp/` : visites, quiz, propositions modérées) et le déploiement |
| [`data/`](data) | Le catalogue JSON `museum_database.json` (55 réussites, 8 salles, 15 domaines), lu sans être modifié |

## Lancer en local

```bash
# API
cd backend
pip install -r requirements.txt -r MCP/requirements.txt
python manage.py migrate --settings=MCP.django_settings
python manage.py load_museum --settings=MCP.django_settings
python manage.py runserver 127.0.0.1:8000 --settings=MCP.django_settings

# Site (autre terminal)
cd frontend
bun install
bun run dev            # http://localhost:8080
```

Tests : `bun run test` (site) · `python manage.py test MCP.museum_api --settings=MCP.django_settings`
et `python manage.py test museum` (API).

## Déploiement

Un seul service Render sert le site, l'API et le serveur MCP
([`backend/MCP/deploy/asgi.py`](backend/MCP/deploy/asgi.py)). Le site y est un build statique
(`backend/MCP/deploy/site/`), à refaire après toute modification du frontend :

```bash
bash musee-2046/backend/MCP/deploy/build_site.sh   # depuis la racine du dépôt, puis commit
```

Réglages Render : voir [`../defi-mcp/README.md`](../defi-mcp/README.md#sur-render-une-seule-adresse).
