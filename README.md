# Projet ARBITRACE : Graphe de Connaissances pour l'Arbitrage International

Ce projet est une plateforme d'investigation technique visant à cartographier les réseaux d'acteurs et les événements procéduraux liés aux arbitrages d'investissement internationaux (notamment l'affaire **Zenith Energy vs République Tunisienne - ICSID ARB/23/18**).

Il utilise une approche de **GraphRAG** (Graph Retrieval-Augmented Generation) combinant extraction déterministe (Regex) et extraction probabiliste (LLM) pour alimenter une base de données orientée graphe **Neo4j**, exposée via une API FastAPI et visualisée dans un dashboard React.

## 🏗️ Architecture du projet

Le projet est organisé en modules numérotés suivant le pipeline de données :

- **01-corpus** : Documents sources (PDF, HTML, Text).
- **02-graphrag** : Pipeline d'extraction par LLM (Ollama) et normalisation pour Neo4j.
- **04-api-fastapi** : Backend API REST pour l'exploration des données.
- **05-frontend** : Interface utilisateur React pour la visualisation interactive.
- **06-documentation** : Documentation technique complète.
- **07-markit-extractor** : Outils de conversion (PDF -> Markdown) et d'extraction déterministe.
- **08-notes-enquete** : Notes d'analyse et playbooks Cypher.

## 🚀 Pipeline de données

```mermaid
graph TD
    A[01-corpus / PDF] --> B[07-markit-extractor]
    B --> C{Méthode d'extraction}
    C -->|Déterministe - Regex| D[CSV / Nodes & Edges]
    C -->|Markdown / Chunks| E[02-graphrag / LLM Ollama]
    E --> F[CSV / Raw Entities & Rels]
    D --> G[Normalization Script]
    F --> G
    G --> H[Neo4j Database]
    H --> I[04-api-fastapi]
    I --> J[05-frontend]
```

## 📖 Documentation détaillée

### Fondations
- [Architecture Générale](06-documentation/ARCHITECTURE.md) : Vue d'ensemble et organisation du dépôt.
- [Pipeline de Données](06-documentation/DATA_PIPELINE.md) : Cycle de vie détaillé de la donnée.
- [Installation et Opérations](06-documentation/OPERATIONS.md) : Procédures d'installation et de lancement.

### Extraction et Modélisation
- [Guide d'extraction](06-documentation/EXTRACTION_GUIDE.md) : Détails sur les méthodes Regex et LLM.
- [Normalisation Neo4j](06-documentation/NORMALIZATION_NEO4J.md) : Nettoyage et import des données.
- [Schéma Neo4j de référence](06-documentation/schema_neo4j_icsid.md) : Modèle de données canonique.

### Services et Interfaces
- [Documentation API Backend](06-documentation/API_BACKEND.md) : Endpoints FastAPI et schémas Pydantic.
- [Documentation Frontend](06-documentation/FRONTEND_DASHBOARD.md) : Composants React et visualisation.

### Références
- [Index des Scripts](06-documentation/SCRIPTS_INDEX.md) : Liste exhaustive des outils disponibles.

## 🛠️ Stack Technique

- **Backend** : Python 3.13, FastAPI, Uvicorn.
- **Frontend** : React, Vite, Tailwind CSS, D3.js (Force Graph).
- **LLM** : Ollama (Modèle Mistral-Nemo).
- **Base de données** : Neo4j (Cypher, APOC).
- **Extraction** : Microsoft MarkitDown, Pandas, Parquet.
- **Investigation** : Obsidian, Cypher Playbooks.
