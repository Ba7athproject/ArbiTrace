# Pipeline de Données : Du PDF au Dashboard

[← Retour à l'architecture](ARCHITECTURE.md)

Ce document détaille le cycle de vie de la donnée au sein du système ARBITRACE, décrivant chaque transformation, du document brut à la visualisation finale.

## 🔄 Vue d'ensemble du flux

1. **Acquisition** : Dépôt du PDF dans `01-corpus`.
2. **Normalisation Textuelle** : Conversion en Markdown via `07-markit-extractor`.
3. **Extraction** : 
   - **Regex** (Faits formels) -> CSV.
   - **LLM** (Relations complexes) -> CSV bruts.
4. **Normalisation Graphe** : Nettoyage, fusion et typage via `02-graphrag/normalize_for_neo4j.py`.
5. **Ingestion** : Chargement dans Neo4j.
6. **Service** : Exposition via `04-api-fastapi`.
7. **Consommation** : Visualisation dans `05-frontend`.

---

## 📄 Étape 1 : Conversion (MarkitDown)
- **Outil** : `07-markit-extractor/src/convert_docs.py`.
- **Entrée** : PDF complexe (contenant tableaux, images, en-têtes).
- **Transformation** : Utilise Microsoft `MarkitDown` pour produire un Markdown structuré qui préserve la hiérarchie du document.
- **Sortie** : Fichier `.md` dans `07-markit-extractor/output/markdown/`.

## 🧠 Étape 2 : Extraction LLM (Ollama)
- **Outil** : `02-graphrag/extract_graph_ollama.py`.
- **Entrée** : Chunks de Markdown (Text Units).
- **Transformation** : 
  - Le texte est envoyé au modèle `mistral-nemo` avec un prompt d'extraction systémique.
  - Le LLM identifie les entités (`PERSON`, `ORG`, `EVENT`, `GEO`) et les relations (`CLAIMANT_AGAINST`, etc.).
- **Sortie** : Fichiers `entities_mistral_nemo.csv` et `relations_mistral_nemo.csv`.

## 🧼 Étape 3 : Normalisation (Rules Engine)
- **Outil** : `02-graphrag/normalize_for_neo4j.py`.
- **Configuration** : `02-graphrag/config/normalization_rules.yaml`.
- **Transformation** :
  - **Correction typographique** : Utilise un dictionnaire de mapping (ex: `ZENATH` -> `ZENITH`).
  - **Heuristiques de typage** : Si un nom contient "MINISTRY", il est étiqueté `Organization`.
  - **Déduplication** : Fusionne les entités ayant le même ID normalisé.
- **Sortie** : `nodes_neo4j.csv` et `edges_neo4j.csv`.

## 🕸️ Étape 4 : Ingestion Neo4j
- **Méthode** : Commande `LOAD CSV` Cypher.
- **Contraintes** : Unicité sur l'ID de chaque label (`Person`, `Organization`, etc.).
- **Structure** : Création des relations avec des propriétés de force (`strength`) et de description.

## ⚡ Étape 5 : Service API
- **Outil** : FastAPI.
- **Transformation** :
  - Exécution de requêtes Cypher avec regroupement (`collect`) pour minimiser le nombre de nœuds retournés.
  - Filtrage des événements orphelins.
- **Sortie** : JSON structuré pour D3.js.

## 📊 Étape 6 : Visualisation
- **Outil** : React Dashboard.
- **Transformation** :
  - Les nœuds sont mappés sur des sprites ou des formes colorées.
  - La timeline est générée dynamiquement en fonction des drapeaux (`is_criminal`, `is_funding`) positionnés lors de l'extraction.
