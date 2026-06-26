from pathlib import Path
import csv

INPUT = Path("po_events.csv")
OUTPUT = Path("po_events_neo4j.csv")
CYPHER_FILE = Path("import_po_events.cypher")

def normalize_case(case_id: str) -> str:
    return case_id.strip().replace("\\", "/")

def main():
    rows = []
    with INPUT.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        for row in reader:
            # simple nettoyage
            row["case"] = normalize_case(row.get("case", ""))
            row["po_number"] = row.get("po_number", "").strip()
            row["date"] = row.get("date", "").strip()
            rows.append(row)

    # on réécrit dans un CSV “propre” pour Neo4j
    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    # génération d’un script Cypher d’import
    cypher = f"""
    USING PERIODIC COMMIT 1000
    LOAD CSV WITH HEADERS FROM 'file:///{OUTPUT.name}' AS row
    FIELDTERMINATOR ','
    MERGE (c:Case {{id: row.case}})
    WITH row, c
    MERGE (e:POEvent {{
        id_event: row.id_event
    }})
    SET e.case = row.case,
        e.po_number = toInteger(row.po_number),
        e.date = row.date,
        e.type = row.type,
        e.short_title = row.short_title,
        e.issues = row.issues,
        e.summary = row.summary,
        e.main_parties_positions = row.main_parties_positions,
        e.decision_core = row.decision_core,
        e.impact_Tunisia = row.impact_Tunisia,
        e.impact_Zenith = row.impact_Zenith,
        e.source_file = row.source_file
    MERGE (e)-[:PART_OF_CASE]->(c);
    """.strip()

    CYPHER_FILE.write_text(cypher, encoding="utf-8")

if __name__ == "__main__":
    main()