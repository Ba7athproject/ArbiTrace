# Documentation de l'API Backend (FastAPI)

[← Retour à l'architecture](ARCHITECTURE.md)

L'API Backend est construite avec **FastAPI**. Elle sert de pont entre la base de données Neo4j et le Frontend React, en transformant les résultats de requêtes Cypher complexes en structures JSON optimisées pour la visualisation.

## 🏗️ Structure du Projet

```text
04-api-fastapi/
├── main.py              # Point d'entrée, Middlewares CORS
├── .env                 # Identifiants Neo4j
├── core/
│   ├── config.py        # Chargement de la config Pydantic
│   └── database.py      # Connexion asynchrone Neo4j (Driver)
├── models/
│   └── schemas.py       # Modèles Pydantic (Request/Response)
└── routers/
    ├── graph.py         # Endpoints pour la cartographie
    ├── timeline.py      # Endpoints pour la chronologie
    └── graphrag.py      # Endpoints de contexte pour LLM
```

## 🔐 Configuration (Variables d'environnement)

Le fichier `.env` à la racine de `04-api-fastapi/` doit contenir :
- `NEO4J_URI` : ex. `bolt://localhost:7687`
- `NEO4J_USER` : ex. `neo4j`
- `NEO4J_PASSWORD` : Mot de passe de la base
- `API_PREFIX` : Par défaut `/api/v1`

## 📡 Endpoints de l'API

### 1. Investigation Graph (`/api/v1/graph`)

#### `GET /case/{case_id}`
Extrait le graphe complet d'une affaire à 1 ou 2 sauts.
- **Paramètre** : `case_id` (ex: `ICSID CASE ARB/23/18`).
- **Retourne** : Un objet `nodes` et `links` compatible avec D3.js.
- **Logique** : Dédoublonne strictement les nœuds et mappe les propriétés Neo4j (labels, dates, flags thématiques).

### 2. Investigation Timeline (`/api/v1/timeline`)

#### `GET /{case_id}/master`
Timeline procédurale complète nettoyée des événements génériques.
- **Retourne** : Liste d'événements triés par date.

#### `GET /{case_id}/thread/{theme}`
Fils thématiques filtrés.
- **Thèmes valides** :
  - `doc` : Production de documents.
  - `funding` : Financement et avances de frais.
  - `criminal` : Pénal et mesures conservatoires.
  - `cci2` : Evidence admission / CCI-2.
  - `transparency` : Transparence et publication.

### 3. GraphRAG Context (`/api/v1/graphrag`)

#### `GET /context/{case_id}`
Génère un pack de données pour alimenter un LLM.
- **Retourne** : Un résumé textuel (`llm_context`) combinant chronologie et relations d'acteurs.

## 🛠️ Modèles de Données (Pydantic)

Les réponses sont validées via les schémas dans `models/schemas.py`.
- `TimelineEvent` : Gère la conversion des types de données Neo4j (ex: `neo4j.time.Date` -> `str`).
- `TimelineResponse` : Structure standard pour les listes d'événements.

## 🚀 Lancement

```powershell
uvicorn main:app --reload
```
Accès à l'interface de test Swagger : `http://localhost:8000/docs`.
