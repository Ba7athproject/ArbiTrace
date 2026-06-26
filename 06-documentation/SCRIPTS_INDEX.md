# Index des Scripts et Outils

Ce document liste l'ensemble des scripts Python et composants disponibles dans le dépôt.

## 02-graphrag/ (Pipeline LLM & Normalisation)

| Script | Description |
| :--- | :--- |
| `extract_graph_ollama.py` | Extrait entités/relations via Ollama (Mistral-Nemo). |
| `normalize_for_neo4j.py` | Nettoie, fusionne et formate les CSV pour Neo4j. |
| `clean_neo4j_exports.py` | Script utilitaire pour nettoyer les fichiers exportés de Neo4j. |
| `final_clean_for_neo4j.py` | Dernière passe de nettoyage avant import. |
| `inspect_graph_outputs.py` | Outil de visualisation rapide des CSV extraits. |
| `inspect_neo4j_live.py` | Vérifie l'état de la base Neo4j en temps réel. |
| `query_icsid.py` | Exemples de requêtes pour interroger la base Neo4j. |

## 04-api-fastapi/ (Backend API)

| Fichier / Dossier | Description |
| :--- | :--- |
| `main.py` | Point d'entrée de l'API, configuration CORS et middleware. |
| `routers/timeline.py` | Gestion des timelines (master et thématiques). |
| `routers/graph.py` | Extraction du graphe de l'affaire pour la cartographie. |
| `routers/graphrag.py` | Génération de packs de contexte pour LLM. |
| `core/database.py` | Gestionnaire de connexion asynchrone à Neo4j. |
| `models/schemas.py` | Définitions Pydantic des modèles de données. |

## 05-frontend/ (Interface Utilisateur)

| Composant / Page | Description |
| :--- | :--- |
| `Dashboard.jsx` | Vue principale regroupant le graphe et la timeline. |
| `NetworkGraph.jsx` | Composant de visualisation interactive du graphe (D3). |
| `Timeline.jsx` | Composant chronologique thématique. |
| `api.js` | Service de communication avec l'API FastAPI. |

## 07-markit-extractor/ (Conversion & Regex)

| Script | Description |
| :--- | :--- |
| `convert_docs.py` | Convertit les PDF/Office en Markdown via MarkitDown. |
| `extract_pdf.py` | Extraction basique de texte de PDF. |
| `extract_trib.py` | Extraction Regex du tribunal et des secrétaires. |
| `extract_participants.py` | Extraction Regex des conseils et représentants légaux. |
| `extract_entities.py` | Extraction générique d'entités par Regex. |
| `structure_creat.py` | Crée l'arborescence de dossiers pour les exports. |
| `po_events_convert.py` | Convertit les Procedural Orders en événements CSV. |
| `case_events_convert.py` | Convertit les événements généraux de l'affaire. |

## Racine du projet

| Script | Description |
| :--- | :--- |
| `extract_graph_ollama.py` | Variante du script d'extraction LLM. |
| `test_ollama.py` | Vérifie la connectivité avec Ollama. |
| `test_embedding.py` | Vérifie la génération de vecteurs (embeddings). |
