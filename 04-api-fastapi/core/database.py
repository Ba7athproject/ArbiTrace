from neo4j import AsyncGraphDatabase
from core.config import settings
import logging

logger = logging.getLogger(__name__)

class Neo4jConnection:
    """Gestionnaire modulaire de la connexion asynchrone à Neo4j."""
    def __init__(self, uri, user, password):
        self.driver = AsyncGraphDatabase.driver(uri, auth=(user, password))

    async def close(self):
        await self.driver.close()

    async def get_session(self):
        """Fournit une session asynchrone pour l'exécution des requêtes."""
        if self.driver is None:
            raise Exception("Driver Neo4j non initialisé.")
        return self.driver.session()

# Instance globale pour l'injection de dépendances
neo4j_db = Neo4jConnection(settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD)

async def get_db():
    """Générateur pour injecter la session Neo4j dans les routes FastAPI."""
    session = await neo4j_db.get_session()
    try:
        yield session
    finally:
        await session.close()