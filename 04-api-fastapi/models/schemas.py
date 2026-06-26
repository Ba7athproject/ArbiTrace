from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Any, Dict

class TimelineEvent(BaseModel):
    """Modèle représentant un événement de la chronologie (issu du Toolkit Cypher)."""
    date: Optional[str] = Field(None, description="Date de l'événement (YYYY-MM-DD)")
    title: Optional[str] = Field(None, description="Titre ou nom de l'événement")
    type: Optional[str] = Field(None, description="Catégorie de l'événement")
    po_number: Optional[int] = Field(None, description="Numéro de l'ordonnance si applicable")
    
    # Flags thématiques OSINT
    doc_production: Optional[bool] = False
    funding: Optional[bool] = False
    criminal: Optional[bool] = False
    cci2: Optional[bool] = False
    transparency: Optional[bool] = False

    @field_validator("date", mode="before")
    @classmethod
    def format_neo4j_date(cls, value):
        """Convertit l'objet neo4j.time.Date en string au format standard"""
        if value is not None:
            return str(value)
        return value

class TimelineResponse(BaseModel):
    """Structure de réponse pour les endpoints de chronologie."""
    case_id: str
    thread_name: str
    events: List[TimelineEvent]