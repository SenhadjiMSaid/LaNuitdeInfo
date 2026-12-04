# Musée 2046 — Nuit de l'Info 2026

Une équipe, un sujet et deux défis. Chacun a son dossier et son README.
**Liens essentiels (vidéos, site en ligne, MCP) : [A_LIRE_EN_PREMIER.md](A_LIRE_EN_PREMIER.md).**

| Dossier | Quoi | En ligne |
|---|---|---|
| [`musee-2046/`](musee-2046) | **Le sujet national** : le Musée 2046, un musée en ligne immersif (3D et mode simple) des réussites humaines de 2026 à 2046. Site React + API Django. | [musee2046-mcp.onrender.com](https://musee2046-mcp.onrender.com/) |
| [`defi-mcp/`](defi-mcp) | **Défi « IA qu'à demander »** : un serveur MCP de 8 tools qui permet à n'importe quel assistant IA de visiter le musée et d'agir dessus (visites, quiz, propositions modérées). | endpoint `https://musee2046-mcp.onrender.com/mcp` |
| [`defi-greenskill/`](defi-greenskill) | **Défi GreenSkill (Salvia Développement)** : une skill Claude qui détecte le code gaspilleur (CPU, mémoire, réseau, base de données, disque), le corrige et **prouve** le gain par la mesure. | — |
| [`demo/`](demo) | Scripts des vidéos de démonstration | — |

```
Visiteur ──> Site (React, musee-2046/frontend) ──┐
                                                 ├──> API Django (musee-2046/backend) ──> SQLite
Assistant IA ──MCP──> defi-mcp/mcp_server ───────┘          /api/  et  /api/mcp/
```

Le site, l'API et le serveur MCP sont servis par **un seul service** Render : ce qu'un assistant crée
par MCP (une visite, un quiz) s'ouvre directement sur le site, et une proposition validée par un humain
apparaît dans le musée.

## Vidéos de démonstration

| Vidéo | Contenu | Script |
|---|---|---|
| **Le site du Musée 2046** | Intro 3D, salles, fiches, frise du temps, « Composer ma visite », accessibilité | [`demo/1-site.md`](demo/1-site.md) |
| **Le serveur MCP** | Recherche, liens, visite et quiz créés par l'IA et ouverts sur le site, proposition confirmée puis modérée | [`demo/2-mcp.md`](demo/2-mcp.md) |

**Les deux vidéos : [dossier Google Drive](https://drive.google.com/drive/folders/1InB26cdnGtfwK6EVb2Xfknqckhrxb5H-?usp=sharing)** (trop lourdes pour GitHub).

## Démarrage rapide (local)

```bash
# 1. API (Python 3.11+)
cd musee-2046/backend
pip install -r requirements.txt -r MCP/requirements.txt
python manage.py migrate --settings=MCP.django_settings
python manage.py load_museum --settings=MCP.django_settings
python manage.py runserver 127.0.0.1:8000 --settings=MCP.django_settings

# 2. Site (Bun ou npm), dans un autre terminal
cd musee-2046/frontend
bun install && bun run dev          # http://localhost:8080

# 3. Serveur MCP : voir defi-mcp/README.md (Claude Desktop, Cursor, VS Code, MCP Inspector)
```

GreenSkill est indépendant : voir [`defi-greenskill/README.md`](defi-greenskill/README.md).
