# Documentation du Frontend Dashboard

[← Retour à l'architecture](ARCHITECTURE.md)

Le Frontend est une application **React** moderne conçue pour l'exploration visuelle des données d'investigation. Elle permet de naviguer dans le graphe social des acteurs et de suivre la chronologie thématique des événements.

## 🏗️ Stack Technique

- **Framework** : React 18+ via Vite.
- **Styling** : Tailwind CSS.
- **Graphes** : `react-force-graph-2d` (basé sur D3.js).
- **Icons** : Lucide React.
- **API Client** : Axios (via `services/api.js`).

## 🧩 Composants Clés

### 1. `NetworkGraph.jsx`
Ce composant gère la visualisation interactive du graphe de connaissances.
- **Simulation de force** : Utilise D3 pour positionner les nœuds dynamiquement.
- **Code Couleur** : Les nœuds sont colorés par label (ex: `Person` en bleu, `Organization` en orange, `Event` en rouge).
- **Interactions** : 
  - Zoom / Pan.
  - Drag des nœuds.
  - Hover pour afficher les descriptions et les forces de relation (`strength`).
- **Logique de filtrage** : Filtre les nœuds et liens orphelins côté client.

### 2. `Timeline.jsx`
Affiche une chronologie verticale des événements.
- **Thématisation** : Permet de basculer entre la timeline "Master" et les fils thématiques (Pénal, Financement, etc.).
- **Indicateurs visuels** : Utilise des "badges" de couleur pour identifier les types d'événements (ex: `Procedural Order`, `Decision`).
- **Synchronisation** : Chargement asynchrone des données depuis les endpoints `/timeline`.

### 3. `Dashboard.jsx`
La page principale qui assemble le graphe (à gauche) et la timeline (à droite).

## 🔌 Connexion à l'API

Le service `src/services/api.js` centralise les appels. Par défaut, il cible `http://localhost:8000/api/v1`.

### Endpoints consommés :
- `GET /graph/case/{case_id}` -> Alimente le NetworkGraph.
- `GET /timeline/{case_id}/master` -> Alimente la timeline principale.
- `GET /timeline/{case_id}/thread/{theme}` -> Alimente les vues thématiques.

## 🚀 Développement Local

1. Installer les dépendances : `npm install`
2. Lancer le serveur de dev : `npm run dev`
3. Le site est accessible sur `http://localhost:5173`.

## 🎨 Design System

L'interface utilise un thème sombre ("Dark Mode") privilégiant le contraste pour l'analyse OSINT.
Les tokens de couleurs sont définis dans `tailwind.config.js` et les styles globaux dans `index.css`.
