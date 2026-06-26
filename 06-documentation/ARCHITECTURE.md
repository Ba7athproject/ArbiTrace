# Architecture du Système ARBITRACE

Ce document décrit l'architecture technique et le flux de données du système de graphe d'investigation.

## Vue d'ensemble

Le système est conçu pour transformer des documents juridiques non structurés (Ordonnances de procédure, décisions, communiqués de presse) en un graphe de connaissances structuré, exposé via une API REST et visualisé dans un tableau de bord interactif.

## Composants de l'Architecture

### 1. Acquisition et Préparation (`01-corpus` & `07-markit-extractor`)
- **Source** : Les documents sont stockés dans `01-corpus/pdf/`.
- **Conversion** : `07-markit-extractor` utilise la bibliothèque `MarkitDown` pour convertir les PDFs en fichiers Markdown (`.md`).
- **Chunking** : Les fichiers Markdown sont découpés en unités de texte ("text units") pour être traités par le LLM.

### 2. Double Pipeline d'Extraction
Le système utilise deux approches complémentaires pour maximiser la précision et la complétude :

#### A. Pipeline Déterministe (`07-markit-extractor/src/`)
- **Outil** : Scripts Python basés sur des expressions régulières (Regex).
- **Cible** : Sections structurées (en-têtes, listes de représentants, composition du tribunal).
- **Sortie** : Fichiers CSV prêts pour la normalisation.

#### B. Pipeline Probabiliste (`02-graphrag/`)
- **Outil** : LLM local (Ollama / Mistral-Nemo).
- **Cible** : Contenu narratif, arguments juridiques, relations complexes.
- **Sortie** : Fichiers CSV bruts (Entities & Relations).

### 3. Normalisation et Réconciliation (`02-graphrag/normalize_for_neo4j.py`)
- **Merging** : Fusion des entités identiques (déduplication).
- **Typage** : Harmonisation des labels Neo4j (`Person`, `Organization`, `Event`, `Location`).
- **Règles** : Piloté par `02-graphrag/config/normalization_rules.yaml`.

### 4. Stockage (Neo4j)
- **Base de données** : Graphe orienté entités et relations.
- **Import** : Scripts Cypher utilisant `LOAD CSV`.

### 5. Backend API (`04-api-fastapi`)
- **Framework** : FastAPI (Python).
- **Rôle** : Fournit les données de chronologie (Timeline) et de graphe (Network) filtrées par affaire et thématique.
- **Sécurité** : Gestion des CORS pour le frontend.

### 6. Frontend Dashboard (`05-frontend`)
- **Framework** : React + Vite + Tailwind CSS.
- **Visualisation** : Graphes de force interactifs (D3/React-Force-Graph) et timelines chronologiques.

## Flux de Données Global

```mermaid
graph TD
    A[01-corpus / PDF] --> B[07-markit-extractor]
    B --> C{Extraction}
    C -->|Regex| D[CSV Nodes/Edges]
    C -->|LLM Ollama| E[02-graphrag / Raw CSV]
    D --> F[Normalization Script]
    E --> F
    F --> G[Neo4j Database]
    G --> H[04-api-fastapi]
    H --> I[05-frontend / Dashboard]
```

## Organisation du Dépôt

| Dossier | Rôle |
| :--- | :--- |
| `00-setup` | Scripts d'initialisation (vides pour l'instant). |
| `01-corpus` | Documents bruts (PDF, HTML, Text). |
| `02-graphrag` | Cœur de l'intelligence (Extraction LLM, Normalisation). |
| `03-llm` | (Réservé) Configurations spécifiques aux modèles. |
| `04-api-fastapi` | Backend API (FastAPI) connectant Neo4j au Frontend. |
| `05-frontend` | Dashboard React pour l'exploration visuelle. |
| `06-documentation` | Référentiel technique et schémas. |
| `07-markit-extractor` | Utilitaires de conversion et d'extraction Regex. |
| `08-notes-enquete` | Espace de travail analytique et playbooks Cypher. |
