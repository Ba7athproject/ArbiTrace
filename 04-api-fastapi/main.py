from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.config import settings
from core.database import neo4j_db
from routers import timeline, graph  # Import du nouveau router

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="API de traitement et d'investigation OSINT sur graphe de connaissances.",
    version="1.0.0"
)

# Configuration CORS pour autoriser le Frontend (React sur port 5174)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclusion des routeurs
app.include_router(timeline.router, prefix=settings.API_PREFIX)
app.include_router(graph.router, prefix=settings.API_PREFIX) # Activation de la route Graph

@app.on_event("shutdown")
async def shutdown_event():
    """Garantit la fermeture propre des connexions à la base de données."""
    await neo4j_db.close()

@app.get("/health")
async def root():
    return {"status": "ok", "message": "Le moteur d'investigation est opérationnel."}