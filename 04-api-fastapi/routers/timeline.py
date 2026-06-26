# app/routers/timeline.py

from fastapi import APIRouter, Depends, HTTPException
from neo4j import AsyncSession
from models.schemas import TimelineResponse, TimelineEvent
from core.database import get_db

router = APIRouter(prefix="/timeline", tags=["Investigation Timeline"])


@router.get("/{case_id:path}/master", response_model=TimelineResponse)
async def get_master_timeline(
    case_id: str,
    session: AsyncSession = Depends(get_db),
):
    """
    Timeline procédurale complète (nettoyée), strictement alignée avec le toolkit Cypher.

    Correspond exactement à :

    MATCH (e:CaseEvent)-[:PART_OF_CASE]->(:Case {id: $case_id})
    WHERE NOT e.name STARTS WITH 'PROCEDURAL ORDER NO.'
      AND NOT e.name STARTS WITH 'ARBITRATION CASE'
      AND NOT e.name STARTS WITH 'ICSID CASE'
    RETURN ...
    """

    query = """
    MATCH (e:CaseEvent)-[:PART_OF_CASE]->(:Case {id: $case_id})
    WHERE NOT e.name STARTS WITH 'PROCEDURAL ORDER NO.'
      AND NOT e.name STARTS WITH 'ARBITRATION CASE'
      AND NOT e.name STARTS WITH 'ICSID CASE'
    RETURN
      e.date               AS date,
      e.name               AS title,
      e.type               AS type,
      e.po_number          AS po_number,
      e.is_doc_production  AS doc_production,
      e.is_funding         AS funding,
      e.is_criminal        AS criminal,
      e.is_cci2            AS cci2,
      e.is_transparency    AS transparency
    ORDER BY e.date, e.po_number
    """

    try:
        result = await session.run(query, case_id=case_id)
        records = await result.data()

        print(f"[DEBUG] Master timeline records count for {case_id}: {len(records)}")
        if records:
            print("[DEBUG] First record:", records[0])

        events = [TimelineEvent(**record) for record in records]

        return TimelineResponse(
            case_id=case_id,
            thread_name="Master Timeline",
            events=events,
        )

    except Exception as e:
        print(f"Erreur Neo4j détectée (master timeline) : {e}")
        raise HTTPException(
            status_code=500,
            detail="Erreur d'extraction Neo4j pour la timeline maîtresse.",
        )


@router.get("/{case_id:path}/thread/{theme}", response_model=TimelineResponse)
async def get_thematic_thread(
    case_id: str,
    theme: str,
    session: AsyncSession = Depends(get_db),
):
    """
    Fils thématiques (doc, funding, pénal, CCI-2, transparence),
    alignés sur les requêtes 2.x du toolkit.
    """

    theme_mapping = {
        # 2.1 Production de documents
        "doc": (
            """
            e.is_doc_production = true
            OR e.type = 'DocumentProduction'
            """,
            "Production de documents",
        ),
        # 2.2 Funding / avances de frais
        "funding": (
            """
            e.is_funding = true
            OR e.type = 'FundingCall'
            """,
            "Financement et Avances de frais",
        ),
        # 2.3 Procédures pénales / mesures conservatoires
        "criminal": (
            """
            e.is_criminal = true
            OR e.type = 'InterimMeasures'
            """,
            "Pénal et Mesures conservatoires",
        ),
        # 2.4 CCI-2
        "cci2": (
            """
            e.is_cci2 = true
            OR e.type = 'EvidenceAdmission'
            """,
            "CCI-2 / sentence antérieure",
        ),
        # 2.5 Transparence / caviardage
        "transparency": (
            """
            e.is_transparency = true
            OR e.type IN ['TransparencyRedaction', 'POIssuance']
            """,
            "Transparence et publication",
        ),
    }

    if theme not in theme_mapping:
        raise HTTPException(
            status_code=400,
            detail="Thème non reconnu. Options valides: criminal, funding, doc, cci2, transparency.",
        )

    condition, thread_name = theme_mapping[theme]

    query = f"""
    MATCH (e:CaseEvent)-[:PART_OF_CASE]->(:Case {{id: $case_id}})
    WHERE {condition}
    RETURN
      e.date               AS date,
      e.name               AS title,
      e.type               AS type,
      e.po_number          AS po_number,
      e.is_doc_production  AS doc_production,
      e.is_funding         AS funding,
      e.is_criminal        AS criminal,
      e.is_cci2            AS cci2,
      e.is_transparency    AS transparency
    ORDER BY e.date, e.po_number
    """

    try:
        result = await session.run(query, case_id=case_id)
        records = await result.data()

        print(
            f"[DEBUG] Thematic timeline '{theme}' records count for {case_id}: {len(records)}"
        )
        if records:
            print("[DEBUG] First record (thread):", records[0])

        events = [TimelineEvent(**record) for record in records]

        return TimelineResponse(
            case_id=case_id,
            thread_name=thread_name,
            events=events,
        )

    except Exception as e:
        print(f"Erreur Neo4j détectée (thread {theme}) : {e}")
        raise HTTPException(
            status_code=500,
            detail="Erreur d'extraction Neo4j pour le fil thématique.",
        )