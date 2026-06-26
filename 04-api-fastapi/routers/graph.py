from fastapi import APIRouter, Depends, HTTPException
from neo4j import AsyncSession
from core.database import get_db

router = APIRouter(prefix="/graph", tags=["Investigation Graph"])


@router.get("/case/{case_id:path}")
async def get_case_graph(
    case_id: str,
    session: AsyncSession = Depends(get_db),
):
    """
    Extrait le graphe de l'affaire avec une logique de dédoublonnage stricte.
    Retourne les nœuds et relations avec les attributs du Toolkit Ba7ath.
    """

    # Cypher avec commentaires // (compatibles Neo4j)
    query = """
    // Récupération du nœud central de type Case
    MATCH (c:Case {id: $case_id})

    // Capture des entités liées à 1 ou 2 sauts (CaseEvent, POEvent, Parties, Counsel, etc.)
    OPTIONAL MATCH path = (c)-[*1..2]-(n)
    WHERE n <> c

    // On regroupe tous les chemins trouvés
    WITH c, collect(DISTINCT path) AS paths

    // Décomposition des chemins en nœuds et relations
    UNWIND paths AS p
    WITH c, nodes(p) AS ns, relationships(p) AS rs

    // On aligne UNWIND nœuds et relations, puis on déduplique
    UNWIND ns AS n
    UNWIND rs AS r
    WITH
        c,
        collect(DISTINCT n) + c AS allNodes,   // inclut le Case central
        collect(DISTINCT r) AS allRels

    // Projection finale des nœuds et liens
    RETURN
        // NŒUDS
        [node IN allNodes
            WHERE coalesce(node.id, elementId(node)) IS NOT NULL
        |
            {
                id: coalesce(node.id, elementId(node)),
                // name > id > 1er label comme label lisible
                label: coalesce(node.name, node.id, labels(node)[0]),

                // Premier label comme groupe (Case, CaseEvent, POEvent, Organization...)
                group: labels(node)[0],

                // Mapping des propriétés clés pour le toolkit
                date: node.date,
                po_number: node.po_number,

                // Flags de catégorisation
                is_transparency: coalesce(node.istransparency, node.is_transparency, false),
                is_criminal: coalesce(node.iscriminal, node.is_criminal, false),
                is_funding: coalesce(node.isfunding, node.is_funding, false),
                is_doc_production: coalesce(node.isdocproduction, node.is_doc_production, false),
                is_cci2: coalesce(node.iscci2, node.is_cci2, false),

                // Type fonctionnel de l’événement / nœud
                type: coalesce(node.type, node.eventtype, "Unknown")
            }
        ] AS nodes,

        // RELATIONS
        [rel IN allRels |
            {
                id: elementId(rel),
                source: coalesce(startNode(rel).id, elementId(startNode(rel))),
                target: coalesce(endNode(rel).id, elementId(endNode(rel))),
                type: type(rel)
            }
        ] AS links
    """

    try:
        result = await session.run(query, case_id=case_id)
        record = await result.single()

        # Si pas de graphe, renvoyer structure vide (évite 500 côté front)
        if not record or not record.get("nodes"):
            return {"nodes": [], "links": []}

        # record est un neo4j.Record, .data() renvoie un dict sérialisable
        return record.data()

    except Exception as e:
        # Log minimal pour debug (remplace par logger structuré en prod)
        print(f"BA7ATH_DEBUG_GRAPH_ERROR: {e}")
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de l'extraction des données Neo4j.",
        )