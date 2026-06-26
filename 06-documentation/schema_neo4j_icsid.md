# Schéma Neo4j de référence pour les affaires ICSID

[← Retour à l'architecture](ARCHITECTURE.md) | [Guide d'extraction](EXTRACTION_GUIDE.md) | [Installation](OPERATIONS.md)

***

Ce document fige un schéma minimal et réutilisable pour modéliser des affaires d'arbitrage ICSID/CIRDI dans Neo4j à partir de fichiers `nodes.csv` et `edges.csv`. Il s'appuie sur la structure observée dans `nodes_final_dedup.csv` et `edges_final.csv`, notamment la coexistence de labels `Organization`, `Person`, `Event`, `Location` et de relations comme `COUNSEL_OF`, `RESPONDENT_IN`, `DISPUTE_RELATION` et `PROCEDURAL_STEP`.[cite:156][cite:157]

## Objectif du modèle

Le modèle vise à représenter un dossier d'arbitrage autour de quatre briques : les acteurs, l'affaire, les événements procéduraux et les relations de rôle. Les CSV actuels montrent que les mêmes entités peuvent apparaître sous plusieurs variantes orthographiques, notamment pour la Tunisie et certaines ordonnances procédurales, ce qui justifie une couche de normalisation avant ou pendant l'import.[cite:156][cite:157]

## Labels retenus

Les labels de base à conserver sont les suivants :

- `Organization` : sociétés demanderesses, cabinets, institutions.
- `Person` : arbitres, counsels, secrétaires, assistants.
- `Event` : affaire, tribunal, audiences, ordonnances, étapes procédurales.
- `Location` : États, pays, éventuellement lieux si le corpus s'élargit.
- `Other` : éléments non encore stabilisés dans le schéma, à réduire dans le temps.

Dans les CSV fournis, `REPUBLIC OF TUNISIA`, `REPUBLIQUE TUNISIENNE` et `RÉPUBLIQUE TUNISIENNE` sont modélisés comme `Location`, tandis que `ICSID CASE ARB/23/18` et `PROCEDURAL ORDER NO. 5` sont modélisés comme `Event`.[cite:156]

## Relations canoniques

Les types de relations à retenir comme base commune sont ceux déjà présents dans `edges_final.csv` : `INVESTOR_STATE_RELATION`, `CLAIMANT_AGAINST`, `RESPONDENT_IN`, `DISPUTE_RELATION`, `COUNSEL_OF`, `PROCEDURAL_STEP`, `PROCEDURAL_EVENT_RELATION` et `RELATED_TO`.[cite:157]

### Sens recommandé des relations

Pour garder un graphe lisible, le sens recommandé est le suivant :

- `(:Person)-[:COUNSEL_OF]->(:Organization|:Location)`
- `(:Organization)-[:CLAIMANT_AGAINST]->(:Location)`
- `(:Organization|:Location)-[:RESPONDENT_IN]->(:Event)`
- `(:Organization)-[:DISPUTE_RELATION]->(:Event)`
- `(:Event)-[:RELATED_TO]->(:Event)` ou `(:Other)-[:RELATED_TO]->(:Event)` selon le besoin
- `(:Event)-[:PROCEDURAL_STEP]->(:Event)` pour rattacher une ordonnance ou étape à l'affaire
- `(:Event)-[:PROCEDURAL_EVENT_RELATION]->(:Event)` pour relier une audience, hearing ou conférence à un tribunal ou à l'affaire

Le fichier `edges_final.csv` suit déjà correctement le sens `Person -> Tunisia` pour `COUNSEL_OF`, par exemple `ME AHMED OUERFELLI,RÉPUBLIQUE TUNISIENNE,COUNSEL_OF`.[cite:157]

## Conventions d'identifiants

Les propriétés minimales de chaque nœud sont `id`, `name` et `description`. Dans les CSV, `id` et `name` sont souvent identiques ; `id` doit rester la clé de travail pour les `MATCH` et `MERGE`.[cite:156]

Conventions recommandées :

- Un seul identifiant canonique par entité.
- Pas de variantes accentuées/non accentuées concurrentes.
- Pas de préfixes honorifiques dans `Person.id` (`ME`, `MME`, `MADAME`, `MONSIEUR`) si l'objectif est une base extensible.
- Une seule forme canonique pour les événements procéduraux (`PROCEDURAL ORDER NO. 3` plutôt que plusieurs variantes).

## Contraintes et index

Les contraintes d'unicité sur `id` pour `Organization`, `Person` et `Event` sécurisent les réimports, tandis qu'un index simple sur `Location(id)` accélère les recherches sur les États.[cite:154]

```cypher
CREATE CONSTRAINT org_id_unique IF NOT EXISTS
FOR (o:Organization)
REQUIRE o.id IS UNIQUE;

CREATE CONSTRAINT person_id_unique IF NOT EXISTS
FOR (p:Person)
REQUIRE p.id IS UNIQUE;

CREATE CONSTRAINT event_id_unique IF NOT EXISTS
FOR (e:Event)
REQUIRE e.id IS UNIQUE;

CREATE INDEX location_id_index IF NOT EXISTS
FOR (l:Location)
ON (l.id);
```

## Schéma d'import recommandé

L'import doit se faire en trois étapes : création des nœuds, normalisation des identifiants canoniques, puis création des relations. Cette séquence est nécessaire car les fichiers actuels contiennent des doublons logiques sur la Tunisie et plusieurs variantes d'ordonnances procédurales.[cite:156][cite:157]

### 1. Création des nœuds

```cypher
LOAD CSV WITH HEADERS FROM 'file:///nodes_final_dedup.csv' AS row
MERGE (n {id: row.id})
SET n.name        = row.name,
    n.description = row.description
FOREACH (_ IN CASE WHEN row.label = 'Person' THEN [1] ELSE [] END | SET n:Person)
FOREACH (_ IN CASE WHEN row.label = 'Organization' THEN [1] ELSE [] END | SET n:Organization)
FOREACH (_ IN CASE WHEN row.label = 'Location' THEN [1] ELSE [] END | SET n:Location)
FOREACH (_ IN CASE WHEN row.label = 'Event' THEN [1] ELSE [] END | SET n:Event)
FOREACH (_ IN CASE WHEN row.label = 'Other' THEN [1] ELSE [] END | SET n:Other);
```

### 2. Normalisation des variantes d'État

Les CSV listent plusieurs variantes de la Tunisie : `REPUBLIC OF TUNISIA`, `REPUBLIQUE DE TUNISIE`, `REPUBLIQUE TUNISIENE`, `REPUBLIQUE TUNISIENNE`, `RÉPUBLIQUE DE TUNISIE` et `RÉPUBLIQUE TUNISIENNE`.[cite:156]

Le principe recommandé est de recréer un seul nœud canonique puis de remapper toutes les relations vers cet identifiant.

```cypher
MERGE (t:Location {id: 'RÉPUBLIQUE TUNISIENNE'})
SET t.name        = 'RÉPUBLIQUE TUNISIENNE',
    t.description = 'Respondent State in ICSID Case ARB/23/18';
```

### 3. Création des relations avec normalisation côté CSV

Le fichier `edges_final.csv` contient des variantes de la Tunisie dans `source_id` et `target_id`, ainsi que des descriptions placeholders comme `<DISPUTE_RELATION>` qui doivent être neutralisées à l'import.[cite:157]

```cypher
LOAD CSV WITH HEADERS FROM 'file:///edges_final.csv' AS row
WITH
  row,
  CASE
    WHEN toUpper(trim(row.source_id)) IN [
      'REPUBLIC OF TUNISIA',
      'REPUBLIQUE DE TUNISIE',
      'REPUBLIQUE TUNISIENE',
      'REPUBLIQUE TUNISIENNE',
      'RÉPUBLIQUE DE TUNISIE',
      'RÉPUBLIQUE TUNISIENNE'
    ] THEN 'RÉPUBLIQUE TUNISIENNE'
    ELSE trim(row.source_id)
  END AS srcId,
  CASE
    WHEN toUpper(trim(row.target_id)) IN [
      'REPUBLIC OF TUNISIA',
      'REPUBLIQUE DE TUNISIE',
      'REPUBLIQUE TUNISIENE',
      'REPUBLIQUE TUNISIENNE',
      'RÉPUBLIQUE DE TUNISIE',
      'RÉPUBLIQUE TUNISIENNE'
    ] THEN 'RÉPUBLIQUE TUNISIENNE'
    ELSE trim(row.target_id)
  END AS tgtId,
  toUpper(trim(row.type)) AS relType,
  CASE
    WHEN row.description IS NULL OR trim(row.description) = '' THEN NULL
    WHEN row.description STARTS WITH '<' AND row.description ENDS WITH '>' THEN NULL
    ELSE row.description
  END AS relDesc,
  CASE
    WHEN row.strength IS NULL OR trim(row.strength) = '' THEN NULL
    ELSE toInteger(row.strength)
  END AS relStrength
MATCH (s {id: srcId})
MATCH (t {id: tgtId})
FOREACH (_ IN CASE WHEN relType = 'INVESTOR_STATE_RELATION' THEN [1] ELSE [] END |
  MERGE (s)-[r:INVESTOR_STATE_RELATION]->(t)
  SET r.description = coalesce(relDesc, r.description),
      r.strength    = coalesce(relStrength, r.strength)
)
FOREACH (_ IN CASE WHEN relType = 'CLAIMANT_AGAINST' THEN [1] ELSE [] END |
  MERGE (s)-[r:CLAIMANT_AGAINST]->(t)
  SET r.description = coalesce(relDesc, r.description),
      r.strength    = coalesce(relStrength, r.strength)
)
FOREACH (_ IN CASE WHEN relType = 'RESPONDENT_IN' THEN [1] ELSE [] END |
  MERGE (s)-[r:RESPONDENT_IN]->(t)
  SET r.description = coalesce(relDesc, r.description),
      r.strength    = coalesce(relStrength, r.strength)
)
FOREACH (_ IN CASE WHEN relType = 'DISPUTE_RELATION' THEN [1] ELSE [] END |
  MERGE (s)-[r:DISPUTE_RELATION]->(t)
  SET r.description = coalesce(relDesc, r.description),
      r.strength    = coalesce(relStrength, r.strength)
)
FOREACH (_ IN CASE WHEN relType = 'COUNSEL_OF' THEN [1] ELSE [] END |
  MERGE (s)-[r:COUNSEL_OF]->(t)
  SET r.description = coalesce(relDesc, r.description),
      r.strength    = coalesce(relStrength, r.strength)
)
FOREACH (_ IN CASE WHEN relType = 'PROCEDURAL_STEP' THEN [1] ELSE [] END |
  MERGE (s)-[r:PROCEDURAL_STEP]->(t)
  SET r.description = coalesce(relDesc, r.description),
      r.strength    = coalesce(relStrength, r.strength)
)
FOREACH (_ IN CASE WHEN relType = 'PROCEDURAL_EVENT_RELATION' THEN [1] ELSE [] END |
  MERGE (s)-[r:PROCEDURAL_EVENT_RELATION]->(t)
  SET r.description = coalesce(relDesc, r.description),
      r.strength    = coalesce(relStrength, r.strength)
)
FOREACH (_ IN CASE WHEN relType = 'RELATED_TO' THEN [1] ELSE [] END |
  MERGE (s)-[r:RELATED_TO]->(t)
  SET r.description = coalesce(relDesc, r.description),
      r.strength    = coalesce(relStrength, r.strength)
);
```

## Nettoyages utiles

### Normaliser les personnes

Les personnes dans `nodes_final_dedup.csv` portent des préfixes honorifiques (`ME AHMED OUERFELLI`, `MME MARIEM JEMAI`, `MADAME LORETTA MALINTOPPEL`, `MONSIEUR HENRI C. ÁLVAREZ KC`) qu'il est préférable de retirer pour rendre le graphe extensible.[cite:156]

```cypher
MATCH (p:Person)
WITH p,
     trim(p.id)   AS rawId,
     trim(p.name) AS rawName
WITH p,
     CASE
       WHEN rawId STARTS WITH 'ME ' THEN substring(rawId, 3)
       WHEN rawId STARTS WITH 'MME ' THEN substring(rawId, 4)
       WHEN rawId STARTS WITH 'MADAME ' THEN substring(rawId, 8)
       WHEN rawId STARTS WITH 'MONSIEUR ' THEN substring(rawId, 9)
       ELSE rawId
     END AS newId,
     CASE
       WHEN rawName STARTS WITH 'ME ' THEN substring(rawName, 3)
       WHEN rawName STARTS WITH 'MME ' THEN substring(rawName, 4)
       WHEN rawName STARTS WITH 'MADAME ' THEN substring(rawName, 8)
       WHEN rawName STARTS WITH 'MONSIEUR ' THEN substring(rawName, 9)
       ELSE rawName
     END AS newName
SET p.id   = newId,
    p.name = newName;
```

### Harmoniser les ordonnances procédurales

Le fichier des nœuds contient plusieurs variantes de l'ordonnance n° 3 (`ORDER NO. 3`, `ORDONNANCE DE PROCEDURE NO 3`, `ORDONNANCE DE PROCÉDURE NO 3`, `ORDONNANCE DE PROCÉDURE NO. 3`, `PROCEDURAL ORDER 3`, `PROCEDURAL ORDER NO. 3`), ce qui justifie une convention unique.[cite:156]

```cypher
MATCH (e:Event)
WHERE toUpper(e.id) IN [
  'ORDER NO. 3',
  'ORDONNANCE DE PROCEDURE NO 3',
  'ORDONNANCE DE PROCÉDURE NO 3',
  'ORDONNANCE DE PROCÉDURE NO. 3',
  'PROCEDURAL ORDER 3',
  'PROCEDURAL ORDER NO. 3'
]
SET e.id   = 'PROCEDURAL ORDER NO. 3',
    e.name = 'PROCEDURAL ORDER NO. 3';
```

## Requêtes Cypher utiles

### Vérifier la présence d'un nœud canonique

```cypher
MATCH (t:Location {id: 'RÉPUBLIQUE TUNISIENNE'})
RETURN t, count(t) AS nb;
```

### Afficher les relations de la Tunisie

```cypher
MATCH (t:Location {id: 'RÉPUBLIQUE TUNISIENNE'})-[r]-(n)
RETURN type(r) AS rel_type, n.id AS other_id, labels(n) AS other_labels, r.description
LIMIT 50;
```

### Voir les counsels de la Tunisie en graphe

Le sens de `COUNSEL_OF` dans les CSV est `Person -> Tunisia`, pas l'inverse.[cite:157]

```cypher
MATCH (x)-[r:COUNSEL_OF]->(t:Location {id: 'RÉPUBLIQUE TUNISIENNE'})
MATCH path = (x)-[r]->(t)
RETURN path;
```

### Voir la constellation autour de la Tunisie et de l'affaire ICSID

```cypher
MATCH (t:Location {id: 'RÉPUBLIQUE TUNISIENNE'})
MATCH p = (t)-[*1..2]-(e:Event {id: 'ICSID CASE ARB/23/18'})
RETURN p
LIMIT 200;
```

### Voir toutes les parties reliées à l'affaire principale

```cypher
MATCH (e:Event {id: 'ICSID CASE ARB/23/18'})
MATCH (n)-[r]->(e)
RETURN n.id AS node, labels(n) AS labels, type(r) AS rel_type, r.description;
```

### Voir counsels et clients en tableau de contrôle

```cypher
MATCH (x)-[r:COUNSEL_OF]->(y)
RETURN x.id AS source, labels(x) AS source_labels, y.id AS target, labels(y) AS target_labels, r.description;
```

## Vérifications à faire après chaque import

Après chaque nouveau cas, il est utile de valider rapidement les points suivants :

- Le nœud canonique de l'État défendeur existe.
- Les parties principales sont reliées à l'affaire.
- Les `COUNSEL_OF` ont le sens attendu.
- Les ordonnances et hearings sont rattachés à l'affaire ou au tribunal.
- Les variantes orthographiques ont été absorbées avant analyse.

## Pipeline recommandé pour les prochains cas

Le pipeline réutilisable est : document source ou PDF → extraction d'entités → génération de `nodes.csv` et `edges.csv` → normalisation des identifiants → import Neo4j → vérification via quelques requêtes de contrôle. Les problèmes rencontrés sur ce cas montrent que la normalisation des États et des événements doit être pensée comme une étape standard du pipeline, pas comme une correction a posteriori.[cite:156][cite:157]
