import os
import json
from pathlib import Path
from neo4j import GraphDatabase
from dotenv import load_dotenv

# Configuration des chemins pour le projet
load_dotenv()
DEFAULT_BASE = Path(__file__).resolve().parent.parent
PROJECT_ROOT = Path(os.getenv("GR_ENQUETES_ROOT", str(DEFAULT_BASE)))
EXPORT_DIR = PROJECT_ROOT / "02-graphrag" / "exports"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

QUERIES = {
    "all_nodes": """
        MATCH (n)
        RETURN labels(n) AS labels, properties(n) AS props
    """,
    "all_edges": """
        MATCH (s)-[r]->(t)
        RETURN 
            labels(s)[0] AS source_label, s.id AS source_id,
            type(r) AS rel_type, properties(r) AS rel_props,
            labels(t)[0] AS target_label, t.id AS target_id
    """
}

def dump_database():
    print(f"Connexion à la base Neo4j ({NEO4J_URI})...")
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    except Exception as e:
        print(f"Erreur de connexion : {e}")
        return
    
    with driver.session() as session:
        for name, query in QUERIES.items():
            print(f"Extraction de la matrice : {name}...")
            try:
                result = session.run(query)
                data = [dict(record) for record in result]
                
                output_file = EXPORT_DIR / f"{name}_dump.json"
                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=4)
                
                print(f"-> {len(data)} enregistrements documentés dans {output_file.name}")
            except Exception as e:
                print(f"Erreur lors de l'extraction de {name} : {e}")
            
    driver.close()
    print("\nExtraction totale terminée. Données prêtes pour l'intégration FastAPI.")

if __name__ == "__main__":
    dump_database()