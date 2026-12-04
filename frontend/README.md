# Musée 2046 — Souvenirs du futur

Une visite immersive et accessible d’un musée orbital fictif. En 2046, une intelligence artificielle projette le visiteur dans ses archives : vingt ans de réussites humaines, de 2026 à 2046, alors que ses souvenirs s’effacent.

Le musée mêle trois types d’entrées : des faits réels de 2026, des recherches en cours et des scénarios imaginés.

## Expérience

- Introduction narrative animée devant la Lune, puis plongée vers le cœur de mémoire.
- Hall 3D circulaire réunissant 8 pavillons, chacun avec sa couleur, sa forme 3D et son icône thématique.
- 55 réussites illustrées, présentées sous forme de cartes dans chaque salle.
- Fiche détaillée en pleine page : problème, solution, description, impact, inspiration réelle, sources et « regard depuis 2046 ».
- Badge de statut sur chaque réussite (« Réalité 2026 », « En développement », « Scénario imaginé ») et filtre par statut.
- Frise du temps interactive de 2026 à 2046, colorée par salle, utilisable au clavier.
- Mode simple sans 3D, qui donne accès à tout le contenu en HTML.
- Agrandissement du texte, prise en charge de `prefers-reduced-motion` et navigation clavier.
- Application web installable (PWA).

## Installation et développement

Prérequis : Node.js 20 ou plus récent.

```bash
npm install
npm run dev
```

Le serveur de développement écoute sur le port 3000.

## Vérification et production

```bash
npm run lint
npm run build
npm run preview
```

Le build de production est généré dans `dist/`. Les routes `/salle/:id` et `/expo/:id` nécessitent un hébergement qui renvoie l’application sur ces URL.

## Données

Tout le contenu vient de `public/data/expositions.json`, qui contient quatre entrées :

| Clé | Contenu |
| --- | --- |
| `museum` | Nom, récit de l’introduction (`recit`), description, années de début et de fin, avertissement |
| `domains` | 15 domaines (IA, santé, espace, climat…) |
| `rooms` | 8 salles, triées par `order` |
| `achievements` | 55 réussites : titre, année, salle, domaine, problème, solution, description, impact, `reality_status`, sources, image et texte alternatif |

Valeurs de `reality_status` : `existing` (fait réel), `in_development` (recherche en cours), `future_scenario` (scénario imaginé).

Les couleurs, formes 3D et icônes des salles sont définies dans `src/data/roomThemes.js` et `src/components/RoomIcon.jsx`.

Les illustrations sont des fichiers WebP de 1600 × 1000 pixels dans `public/images/achievements/`, nommés d’après l’identifiant de la réussite (`ach-001.webp`…). Une réussite sans image affiche une vignette de remplacement aux couleurs de sa salle.

## Structure

```text
public/
  data/expositions.json        Récit, salles et réussites
  images/achievements/         Illustrations WebP
src/
  components/                  En-tête, introduction, frise, badges, icônes, images
  data/roomThemes.js           Couleur et forme de chaque salle
  hooks/                       Chargement des données et préférences d’accessibilité
  pages/                       Hall, salle, fiche et page introuvable
  three/                       Scènes Three.js (intro, hall, salle)
  App.jsx                      Routes et état général de la visite
  index.css                    Styles et adaptations mobiles
```

## Accessibilité

Le bouton « Mode simple » désactive la 3D. Il s’active automatiquement si WebGL est indisponible ou si le système demande moins d’animations. Les objets 3D ont des équivalents HTML, toutes les actions sont accessibles au clavier, Échap ferme les fiches et les panneaux, et Alt + flèches gauche/droite parcourt les réussites d’une salle. Les préférences sont conservées dans le navigateur.
