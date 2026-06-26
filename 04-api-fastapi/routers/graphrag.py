# routers/graphrag.py

from fastapi import APIRouter, Depends, HTTPException, Query
from neo4j import AsyncSession
from core.database import get_db
from datetime import date

router = APIRouter(prefix="/graphrag", tags=["GraphRAG"])

@router.get("/context/{case_id}")
async def get_graphrag_context(
    case_id: str,
    theme: str = Query("all", regex="^(all|criminal|funding|doc|transparency|cci2)$"),
    since: str | None = None,
    session: AsyncSession = Depends(get_db),
):
    """
    Retourne un pack de contexte textuel + graphe pour LLM (GraphRAG light).
    """

    # 1) Fil d'événements (timeline thématique)
    theme_condition = {
        "all": "true",
        "criminal": "e.is_criminal = true OR e.type = 'InterimMeasures'",
        "funding": "e.is_funding = true OR e.type = 'FundingCall'",
        "doc": "e.is_doc_production = true OR e.type = 'DocumentProduction'",
        "transparency": "e.is_transparency = true OR e.type IN ['TransparencyRedaction','POIssuance']",
        "cci2": "e.is_cci2 = true OR e.type = 'EvidenceAdmission'",
    }[theme]

    date_filter = ""
    if since:
        date_filter = "AND e.date >= date($since)"

    events_query = f"""
    MATCH (e:CaseEvent)-[:PART_OF_CASE]->(:Case {{id: $case_id}})
    WHERE ({theme_condition}) {date_filter}
    RETURN
      e.date AS date,
      e.name AS title,
      e.type AS type,
      e.po_number AS po_number,
      e.is_criminal AS criminal,
      e.is_funding AS funding,
      e.is_doc_production AS doc_production,
      e.is_transparency AS transparency,
      e.is_cci2 AS cci2
    ORDER BY e.date, e.po_number
    """

    # 2) Sous-graphe relationnel autour de ces events (parties, organisations)
    graph_query = f"""
    MATCH (c:Case {{id: $case_id}})
    MATCH (e:CaseEvent)-[:PART_OF_CASE]->(c)
    WHERE ({theme_condition}) {date_filter}
    WITH collect(e) AS events, c
    MATCH (events)-[r]-(n)
    RETURN
      c AS case,
      events AS events,
      collect(distinct r) AS rels,
      collect(distinct n) AS neighbors
    """

    try:
        events_res = await session.run(events_query, case_id=case_id, since=since)
        events = await events_res.data()

        graph_res = await session.run(graph_query, case_id=case_id, since=since)
        graph_records = await graph_res.data()
    except Exception as e:
        print("Neo4j GraphRAG error:", e)
        raise HTTPException(500, "Erreur Neo4j pour le contexte GraphRAG")

    if not graph_records:
        return {
            "case_id": case_id,
            "theme": theme,
            "events": events,
            "nodes": [],
            "links": [],
            "llm_context": "",
        }

    record = graph_records[0]
    case_node = record.get("case")
    events_nodes = record.get("events") or []
    neighbors = record.get("neighbors") or []
    rels = record.get("rels") or []

    # 3) Construction d'un résumé textuel pour LLM (context pack)
    def clean_title(title: str | None):
        if not title:
            return ""
        return title.split("_")[0]

    lines = []
    lines.append(f"Affaire: {case_node.get('id')} – {case_node.get('name','')}")
    lines.append(f"Thème: {theme}")
    lines.append("")
    lines.append("Chronologie pertinente:")
    for ev in events:
        flags = []
        if ev["criminal"]:
            flags.append("pénal")
        if ev["funding"]:
            flags.append("financement")
        if ev["doc_production"]:
            flags.append("production de documents")
        if ev["transparency"]:
            flags.append("transparence")
        if ev["cci2"]:
            flags.append("CCI-2")

        flag_str = f" [{', '.join(flags)}]" if flags else ""
        lines.append(
            f"- {ev['date']}: {clean_title(ev['title'])} ({ev['type']}){flag_str}"
        )

    lines.append("")
    lines.append("Acteurs liés dans le graphe:")
    for n in neighbors:
        g = n.get("group") or n.labels if hasattr(n, "labels") else ""
        name = n.get("name") or n.get("label") or n.get("id")
        lines.append(f"- {g}: {name}")

    llm_context = "\n".join(lines)

    # 4) Structure JSON retournée
    return {
        "case_id": case_id,
        "theme": theme,
        "events": events,
        "nodes": [case_node, *events_nodes, *neighbors],
        "links": [
            {
                "source": r.start_node.id,
                "target": r.end_node.id,
                "type": r.type,
            }
            for r in rels
            if hasattr(r, "start_node")
        ],
        "llm_context": llm_context,
    }