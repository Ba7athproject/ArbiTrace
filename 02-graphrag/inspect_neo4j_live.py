import os
from pathlib import Path
from neo4j import GraphDatabase
from dotenv import load_dotenv

# -----------------------------------------------------------------------------
# CONFIGURATION
# -----------------------------------------------------------------------------
load_dotenv()

DEFAULT_BASE = Path(__file__).resolve().parent.parent
PROJECT_ROOT = Path(os.getenv("GR_ENQUETES_ROOT", str(DEFAULT_BASE)))
OUTPUT_DIR = PROJECT_ROOT / "02-graphrag" / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

AUDIT_FILE = OUTPUT_DIR / "neo4j_audit_report.txt"

# Identifiants Neo4j (à adapter dans ton .env idéalement)
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password") # Change par ton mot de passe

# -----------------------------------------------------------------------------
# REQUÊTES D'AUDIT CYPHER
# -----------------------------------------------------------------------------
QUERIES = {
    "1. Comptage des Nœuds par Label": """
        MATCH (n) 
        RETURN labels(n)[0] AS Label, count(n) AS Total 
        ORDER BY Total DESC
    """,
    "2. Comptage des Relations par Type": """
        MATCH ()-[r]->() 
        RETURN type(r) AS RelationType, count(r) AS Total 
        ORDER BY Total DESC
    """,
    "3. Échantillon de Nœuds (Top 5 par Label)": """
        MATCH (n)
        WITH labels(n)[0] AS Label, n
        ORDER BY n.id
        WITH Label, collect(n)[..5] AS Nodes
        UNWIND Nodes AS n
        RETURN Label, n.id AS ID, n.name AS Name
    """,
    "4. Vérification spécifique affaire Zenith (ARB/23/18)": """
        MATCH (e:Event)
        WHERE e.id CONTAINS 'ARB/23/18'
        OPTIONAL MATCH (n)-[r]->(e)
        RETURN e.id AS TargetEvent, labels(n)[0] AS SourceLabel, n.id AS SourceID, type(r) AS Relation
        LIMIT 20
    """,
    "5. Vérification du Nœud Tunisie": """
        MATCH (t:Location)
        WHERE t.id CONTAINS 'TUNIS'
        OPTIONAL MATCH (t)-[r]-(other)
        RETURN t.id AS TunisiaNode, type(r) AS Relation, labels(other)[0] AS OtherLabel, other.id AS OtherID
        LIMIT 20
    """
}

# -----------------------------------------------------------------------------
# FONCTION PRINCIPALE
# -----------------------------------------------------------------------------
def run_audit():
    print(f"Connexion à Neo4j sur {NEO4J_URI}...")
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        driver.verify_connectivity()
    except Exception as e:
        print(f"❌ Erreur de connexion à Neo4j : {e}")
        print("Assure-toi que Neo4j Desktop ou ton conteneur Docker est bien démarré.")
        return

    print("Génération du rapport d'audit...")
    with open(AUDIT_FILE, "w", encoding="utf-8") as f:
        f.write("====================================================\n")
        f.write(" RAPPORT D'AUDIT NEO4J - PROJET GR_ENQUETES\n")
        f.write("====================================================\n\n")

        with driver.session() as session:
            for title, query in QUERIES.items():
                print(f"Exécution : {title}")
                f.write(f"--- {title} ---\n")
                
                try:
                    result = session.run(query)
                    records = list(result)
                    
                    if not records:
                        f.write("Aucun résultat.\n\n")
                        continue
                        
                    # Récupération des clés (noms de colonnes)
                    keys = records[0].keys()
                    header = " | ".join(keys)
                    f.write(header + "\n")
                    f.write("-" * len(header) + "\n")
                    
                    for record in records:
                        row = " | ".join(str(record[k]) for k in keys)
                        f.write(row + "\n")
                    
                    f.write("\n")
                except Exception as e:
                    f.write(f"Erreur lors de l'exécution de la requête : {e}\n\n")
                    
    driver.close()
    print(f"✅ Audit terminé. Rapport généré ici : {AUDIT_FILE}")

if __name__ == "__main__":
    run_audit()