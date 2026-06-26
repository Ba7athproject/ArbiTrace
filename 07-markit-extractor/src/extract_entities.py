from pathlib import Path
import csv
import re

# Nouveau : on importe le module que tu as créé
from extract_trib import build_nodes_edges_from_op


BASE_DIR = Path(__file__).resolve().parent.parent
MD_DIR = BASE_DIR / "output" / "markdown" / "pdf"
CSV_OUT_DIR = BASE_DIR / "output" / "csv"


def iter_markdown_files():
    for path in MD_DIR.glob("*.md"):
        yield path


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def add_node(nodes: dict, id_: str, name: str, label: str, description: str = ""):
    id_ = id_.strip()
    if not id_:
        return
    if id_ in nodes:
        if description and not nodes[id_]["description"]:
            nodes[id_]["description"] = description
        return
    nodes[id_] = {
        "id": id_,
        "name": name.strip() or id_,
        "label": label,
        "description": description.strip(),
    }


def add_edge(
    edges: list,
    source_id: str,
    target_id: str,
    rel_type: str,
    description: str = "",
    strength: int | None = None,
):
    source_id = source_id.strip()
    target_id = target_id.strip()
    if not source_id or not target_id:
        return
    edge = {
        "source_id": source_id,
        "target_id": target_id,
        "type": rel_type,
        "description": description.strip() or rel_type,
        "strength": strength if strength is not None else "",
    }
    if edge not in edges:
        edges.append(edge)


def write_nodes(nodes: dict, path: Path):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "name", "label", "description"])
        writer.writeheader()
        for node in nodes.values():
            writer.writerow(node)


def write_edges(edges: list, path: Path):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "source_id",
                "target_id",
                "type",
                "description",
                "strength",
            ],
        )
        writer.writeheader()
        for e in edges:
            writer.writerow(e)


CASE_ID = "ICSID CASE ARB/23/18"
CASE_NODE_ID = CASE_ID
STATE_ID = "RÉPUBLIQUE TUNISIENNE"
STATE_NAME = "RÉPUBLIQUE TUNISIENNE"


ORDER_PATTERN = re.compile(
    r"(ORDONNANCE DE PROC[ÉE]DURE N[°O]\s*\d+|PROCEDURAL ORDER NO\.?\s*\d+)",
    re.IGNORECASE,
)


def normalize_order_id(raw: str) -> str:
    raw_up = raw.upper()
    num_match = re.search(r"(\d+)", raw_up)
    if not num_match:
        return raw_up.strip()
    num = num_match.group(1)
    return f"PROCEDURAL ORDER NO. {num}"


def detect_doc_id(text: str) -> str | None:
    """
    Retourne un doc_id court de type 'OP1', 'OP2', 'OP3', 'OP4' à partir du texte.
    """
    # formats FR
    m = re.search(r"ORDONNANCE DE PROC[ÉE]DURE\s*no?\s*(\d+)", text, flags=re.I)
    if m:
        return f"OP{m.group(1)}"
    # formats EN si jamais
    m = re.search(r"PROCEDURAL ORDER NO\.?\s*(\d+)", text, flags=re.I)
    if m:
        return f"OP{m.group(1)}"
    return None


def extract_procedural_orders(text: str, nodes: dict, edges: list):
    matches = list(ORDER_PATTERN.finditer(text))
    for m in matches:
        raw = m.group(0)
        norm = normalize_order_id(raw)
        add_node(
            nodes,
            norm,
            norm,
            "Event",
            "Procedural order in ICSID Case ARB/23/18",
        )
        add_edge(
            edges,
            norm,
            CASE_NODE_ID,
            "PROCEDURAL_STEP",
            "Procedural order issued in ARB/23/18",
            strength=9,
        )


def extract_from_document(text: str, nodes: dict, edges: list):
    # 1. Affaire ICSID
    add_node(
        nodes,
        CASE_NODE_ID,
        CASE_ID,
        "Event",
        "ICSID arbitration case ARB/23/18 (Zenith vs Tunisia)",
    )

    # 2. État défendeur (Tunisie)
    add_node(
        nodes,
        STATE_ID,
        STATE_NAME,
        "Location",
        "Respondent State in ICSID Case ARB/23/18",
    )

    # 3. Parties Zenith / co-claimants (heuristique simple)
    claimants = {
        "ZENITH ENERGY AFRICA LTD.": "Investor company claiming against Tunisia",
        "ZENITH OVERSEAS ASSETS LTD.": "Related entity to Zenith Energy Africa Ltd.",
        "COMPAGNIE DU DÉSERT LTD.": "Compagnie du Désert Ltd., claimant entity",
        "COMPAGNIE DU DÉSARET LTD.": "Compagnie du Désaret Ltd., claimant entity",
    }

    text_norm = text.lower()

    for cid, cdesc in claimants.items():
        cid_norm = cid.lower()
        if cid_norm in text_norm:
            add_node(nodes, cid, cid, "Organization", cdesc)
            add_edge(
                edges,
                cid,
                STATE_ID,
                "INVESTOR_STATE_RELATION",
                "Investor-state relationship in ARB/23/18",
                strength=8,
            )
            add_edge(
                edges,
                cid,
                CASE_NODE_ID,
                "DISPUTE_RELATION",
                "Is party to ICSID Case ARB/23/18",
                strength=9,
            )

    # 3bis. Tribunal, secrétaire, assistant, counsels et représentants (OP1, OP2, etc.)
    doc_id = detect_doc_id(text)
    if doc_id:
        try:
            trib_nodes, trib_edges = build_nodes_edges_from_op(
                text=text,
                case_id=CASE_NODE_ID,
                doc_id=doc_id,
            )
        except TypeError:
            # au cas où tu as défini build_nodes_edges_from_op(text, case_id, doc_id)
            trib_nodes, trib_edges = build_nodes_edges_from_op(text, CASE_NODE_ID, doc_id)

        # Remap nodes du module extract_trib vers ton format
        for n in trib_nodes:
            nid = n.get("id") or ""
            label = n.get("type") or "Entity"  # Person / Organization / Case...
            name = n.get("label") or nid
            desc = n.get("role") or ""

            if nid:
                add_node(nodes, nid, name, label, desc)

        # Remap edges du module extract_trib vers ton format
        for e in trib_edges:
            src = e.get("source") or ""
            tgt = e.get("target") or ""
            etype = e.get("type") or ""
            role = e.get("role") or ""
            if not src or not tgt or not etype:
                continue

            desc = role or etype
            add_edge(edges, src, tgt, etype, desc)

    # 4. Ordonnances / Procedural Orders
    extract_procedural_orders(text, nodes, edges)


def main():
    CSV_OUT_DIR.mkdir(parents=True, exist_ok=True)
    nodes_path = CSV_OUT_DIR / "nodes_arb23_18_auto.csv"
    edges_path = CSV_OUT_DIR / "edges_arb23_18_auto.csv"

    nodes = {}
    edges = []

    for md_file in iter_markdown_files():
        text = load_text(md_file)

        # Filtrer : docs Zenith/Tunisia ARB/23/18
        if "ARB/23/18" not in text and "ARB-23-18" not in text and "ARB2318" not in text:
            continue

        print(f"Processing {md_file.name}")
        extract_from_document(text, nodes, edges)

    write_nodes(nodes, nodes_path)
    write_edges(edges, edges_path)
    print(f"Wrote {nodes_path} and {edges_path}")


if __name__ == "__main__":
    main()