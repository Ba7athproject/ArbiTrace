# Guide d'Extraction des Données

Ce guide explique comment extraire des entités et des relations à partir des documents du corpus.

## 1. Conversion des documents (MarkitDown)

Avant toute extraction, les documents PDF/Docx doivent être convertis en Markdown pour faciliter le traitement par le LLM.

- **Script** : `07-markit-extractor/src/convert_docs.py` (ou commande directe via MarkitDown).
- **Sortie** : Fichiers `.md` dans `07-markit-extractor/output/markdown/`.

## 2. Extraction Déterministe (Regex)

Utilisée pour les documents ayant une structure formelle fixe (ex: Ordonnances de Procédure ICSID).

### Scripts disponibles dans `07-markit-extractor/src/` :
- `extract_trib.py` : Extrait la composition du tribunal arbitral, le secrétariat et les assistants.
- `extract_participants.py` : Extrait les représentants légaux (cabinets, avocats) pour chaque partie.
- `po_events_convert.py` : Extrait la chronologie des événements (Procedural Orders).

### Utilisation :
Ces scripts cherchent des patterns spécifiques comme "Membres du Tribunal" ou "9. Représentation des Parties".

## 3. Extraction Probabiliste (GraphRAG / LLM)

Utilisée pour le contenu textuel libre et les relations complexes.

### Script principal : `02-graphrag/extract_graph_ollama.py`

#### Fonctionnement :
1. **Chargement** : Lit les "text units" depuis `02-graphrag/output/text_units.parquet`.
2. **LLM** : Envoie chaque chunk à Ollama (Modèle par défaut : `mistral-nemo`).
3. **Prompt** : Utilise un prompt spécialisé en arbitrage international et secteur pétrolier.
4. **Parsing** : Extrait les entités et relations au format `(entity<|>...)` et `(relationship<|>...)`.

#### Types d'entités extraites :
- `ORGANIZATION` : Sociétés, Ministères, Cabinets d'avocats.
- `PERSON` : Individus, Arbitres, Conseils.
- `GEO` : États, Villes, Concessions géographiques.
- `EVENT` : Affaires, Audiences, Décisions.

#### Types de relations extraites :
- `INVESTOR_STATE_RELATION`
- `DISPUTE_RELATION`
- `ASSET_RELATION`
- `AMOUNT_RELATION`
- `PROCEDURAL_ROLE_RELATION`
- `COUNSEL_RELATION`
- `PROCEDURAL_EVENT_RELATION`

## 4. Utilisation du Framework Microsoft GraphRAG

En complément des scripts d'extraction personnalisés, le projet est configuré pour utiliser le framework [Microsoft GraphRAG](https://microsoft.github.io/graphrag/).

- **Configuration** : `02-graphrag/settings.yaml`.
- **Modèle d'Embeddings** : `nomic-embed-text:latest` via Ollama.
- **Chunking** : Découpage par tokens (taille 800, recouvrement 100).
- **Indexation** : Utilise LanceDB pour le stockage vectoriel local.

## 5. Recommandations pour l'extraction

- **Précision vs Rappel** : Le prompt LLM est configuré pour privilégier la précision. Si une information est ambiguë, le système ne doit pas l'extraire.
- **Contexte local** : Toujours utiliser des modèles ayant une fenêtre de contexte suffisante (au moins 12k tokens) même si le chunking est à 1k ou 2k.
- **Conservation des IDs** : Les IDs de source (document original) sont propagés tout au long du pipeline pour permettre la traçabilité (provenance des données).
