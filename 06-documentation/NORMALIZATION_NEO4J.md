# Normalisation et Import Neo4j

Une fois les données extraites, elles doivent être nettoyées et harmonisées avant d'être injectées dans Neo4j.

## 1. Processus de Normalisation

Le script `02-graphrag/normalize_for_neo4j.py` centralise la logique de nettoyage.

### Actions effectuées :
- **Normalisation des noms** : Mise en majuscules, suppression des guillemets et correction de typos via le YAML.
- **Harmonisation des types (Labels)** : Mappe les types LLM vers `Person`, `Organization`, `Location`, `Event`.
- **Heuristiques** : Utilise des préfixes (ex: "Me ") et mots-clés pour corriger les types erronés.
- **Extraction des relations** : Analyse la description pour extraire un type (ex: `COUNSEL_OF`).
- **Fusion (Merging)** : Déduplication basée sur l'ID normalisé.

## 2. Configuration des Règles (`normalization_rules.yaml`)

Le script est piloté par `02-graphrag/config/normalization_rules.yaml`. Ce fichier permet d'ajuster le comportement sans modifier le code.

### Sections principales :
- **`typo_corrections`** : Dictionnaire de remplacement pour corriger les erreurs (ex: `ZENATH` -> `ZENITH`).
- **`type_heuristics`** : Listes de mots-clés pour forcer le label Neo4j d'un nœud.
- **`relation_keywords`** : Mapping symbolique des types de relations.

---

## 3. Chargement dans Neo4j

L'import se fait via des commandes Cypher `LOAD CSV`.

### Fichiers d'import générés :
- `nodes_neo4j.csv` : Liste des nœuds avec `id`, `name`, `label`, `description`.
- `edges_neo4j.csv` : Liste des relations avec `source_id`, `target_id`, `type`, `description`, `strength`.

### Procédure d'import recommandée :

1. **Création des contraintes d'unicité** :
   ```cypher
   CREATE CONSTRAINT ON (n:Organization) ASSERT n.id IS UNIQUE;
   CREATE CONSTRAINT ON (n:Person) ASSERT n.id IS UNIQUE;
   CREATE CONSTRAINT ON (n:Event) ASSERT n.id IS UNIQUE;
   CREATE CONSTRAINT ON (n:Location) ASSERT n.id IS UNIQUE;
   ```

2. **Import des nœuds** :
   ```cypher
   LOAD CSV WITH HEADERS FROM 'file:///nodes_neo4j.csv' AS row
   MERGE (n {id: row.id})
   SET n.name = row.name,
       n.description = row.description
   WITH n, row
   CALL apoc.create.addLabels(n, [row.label]) YIELD node
   RETURN count(*);
   ```

3. **Import des relations** :
   ```cypher
   LOAD CSV WITH HEADERS FROM 'file:///edges_neo4j.csv' AS row
   MATCH (s {id: row.source_id})
   MATCH (t {id: row.target_id})
   CALL apoc.create.relationship(s, row.type, {
       description: row.description,
       strength: toInteger(row.strength)
   }, t) YIELD rel
   RETURN count(*);
   ```

## 3. Schéma de référence

Pour une description exhaustive du modèle de données (attributs, sens des relations, conventions d'identifiants), consultez le document :
👉 [Schéma Neo4j de référence](schema_neo4j_icsid.md)
