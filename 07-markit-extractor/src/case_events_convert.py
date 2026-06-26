from pathlib import Path
import csv

INPUT = Path("case_events.csv")
OUTPUT = Path("case_events_neo4j.csv")
CYPHER_FILE = Path("import_case_events.cypher")

def normalize_case(case_id: str) -> str:
    return case_id.strip().replace("\\", "/")

def main():
    rows = []
    with INPUT.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        for row in reader:
            row["case"] = normalize_case(row.get("case", ""))
            row["date"] = row.get("date", "").strip()
            rows.append(row)

    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)

    cypher = f"""
    LOAD CSV WITH HEADERS FROM 'file:///{OUTPUT.name}' AS row
    FIELDTERMINATOR ','
    MERGE (c:Case {{id: row.case}})
    WITH row, c
    MERGE (e:CaseEvent {{id_event: row.id_event}})
    SET e.date = row.date,
        e.event_type = row.event_type,
        e.title = row.title,
        e.description = row.description,
        e.source_doc = row.source_doc,
        e.related_po_number = row.related_po_number
    MERGE (e)-[:PART_OF_CASE]->(c);
    """.strip()

    CYPHER_FILE.write_text(cypher, encoding="utf-8")

if __name__ == "__main__":
    main()