from pathlib import Path
import re
import csv

BASE_DIR = Path("/chemin/vers/ton/corpus")  # à adapter
OUTPUT_CSV = Path("po_events.csv")

PO_HEADER = [
    "id_event",
    "case",
    "po_number",
    "date",
    "type",
    "short_title",
    "issues",
    "summary",
    "main_parties_positions",
    "decision_core",
    "impact_Tunisia",
    "impact_Zenith",
    "source_file",
]

po_pattern = re.compile(r"ORDONNANCE DE PROCDURE n[° ]+(\d+)", re.IGNORECASE)
date_pattern = re.compile(r"Le\s+(\d{1,2}\s+\w+\s+\d{4})", re.IGNORECASE)
case_pattern = re.compile(r"Affaire\s+CIRDI\s+([A-Z]+[0-9/\\-]+)", re.IGNORECASE)

def infer_type(text, po_number):
    t = text.lower()
    if "mesure conservatoire" in t or "mesures conservatoires" in t:
        if "quote-part de provision" in t or "frais d'arbitrage" in t:
            return "PO_Interim_Measures_Fees"
        return "PO_Interim_Measures_Criminal_Proceedings"
    if "production de documents" in t or "redfern schedule" in t.lower():
        return "PO_Document_Production"
    if "transparence" in t or "caviardage" in t:
        return "PO_Transparency"
    return f"PO_Generic_{po_number}"

def extract_meta(text, filename):
    po_match = po_pattern.search(text)
    case_match = case_pattern.search(text)
    date_match = date_pattern.search(text)

    po_number = po_match.group(1) if po_match else ""
    case_id = case_match.group(1).replace("\\", "/") if case_match else ""
    raw_date = date_match.group(1) if date_match else ""

    # tu peux ensuite normaliser raw_date → YYYY-MM-DD avec dateparser
    return po_number, case_id, raw_date

def extract_blocks(text):
    # Très simple: découpe par sections ICSID standard
    blocks = {}
    sections = [
        "I. INTRODUCTION",
        "II. LHISTORIQUE DE LA PROCDURE",
        "III. LES POSITIONS DES PARTIES",
        "IV. RGLES APPLICABLES ET ANALYSE DU TRIBUNAL",
        "V. LA DCISION DU TRIBUNAL",
    ]
    indices = {}
    for s in sections:
        idx = text.find(s)
        if idx != -1:
            indices[idx] = s

    sorted_idx = sorted(indices.items())
    for i, (start, title) in enumerate(sorted_idx):
        end = sorted_idx[i + 1][0] if i + 1 < len(sorted_idx) else len(text)
        blocks[title] = text[start:end]

    return blocks

def main():
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(PO_HEADER)

        for path in BASE_DIR.rglob("*.md"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            po_match = po_pattern.search(text)
            if not po_match:
                continue  # pas une OP ICSID, on skip

            po_number, case_id, raw_date = extract_meta(text, path.name)
            blocks = extract_blocks(text)
            po_type = infer_type(text, po_number)

            # Pour l’instant, on met des placeholders dans les champs “narratifs”
            id_event = f"ICSID_PO_{po_number}"
            short_title = ""  # à compléter (règles + éventuellement LLM)
            issues = ""
            summary = ""
            main_parties_positions = ""
            decision_core = ""
            impact_tn = ""
            impact_zenith = ""

            writer.writerow([
                id_event,
                case_id,
                po_number,
                raw_date,
                po_type,
                short_title,
                issues,
                summary,
                main_parties_positions,
                decision_core,
                impact_tn,
                impact_zenith,
                path.name,
            ])

if __name__ == "__main__":
    main()