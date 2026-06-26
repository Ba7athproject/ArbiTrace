import re
import unicodedata
from typing import List, Dict, Tuple


def slugify(text: str) -> str:
    text = text.strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return re.sub(r"_+", "_", text).strip("_")


def extract_tribunal_block(text: str) -> Dict[str, List[Dict]]:
    """
    Extrait Membres du Tribunal, Secrétaire, Assistant à partir de l’en-tête OP1.
    """
    res = {"members": [], "secretary": None, "assistant": None}

    # 1) Membres du Tribunal
    m = re.search(
        r"Membres du Tribunal(?P<body>.+?)(Secr[ée]taire du Tribunal|Assistant du Tribunal|9\.)",
        text,
        flags=re.S,
    )
    if m:
        body = m.group("body")
        # On découpe grossièrement sur des séquences Nom, Rôle
        # ex: "Mme Loretta Malintoppi, Prsident du Tribunal M. Henri..."
        chunks = re.split(r"\s(?=M[\.me]|Mme|M\.)", body)
        for ch in chunks:
            ch = ch.strip()
            if not ch:
                continue
            # Nom, Rôle
            m2 = re.match(r"(?P<name>.+?),(?P<role>.+)", ch)
            if not m2:
                continue
            name = m2.group("name").strip()
            role = m2.group("role").strip()
            res["members"].append({"name": name, "role": role})

    # 2) Secrétaire du Tribunal
    m = re.search(
        r"Secr[ée]taire du Tribunal\s+(?P<line>.+?)(Assistant du Tribunal|9\.)",
        text,
        flags=re.S,
    )
    if m:
        line = m.group("line").strip()
        # Ex: "Mme Aurlia Antonietti"
        name = line.split("\n")[0].strip()
        res["secretary"] = {"name": name, "role": "Secretaire du Tribunal"}

    # 3) Assistant du Tribunal
    m = re.search(
        r"Assistant du Tribunal\s+(?P<line>.+?)(9\.|Repr[ée]sentation des Parties)",
        text,
        flags=re.S,
    )
    if m:
        line = m.group("line").strip()
        name = line.split("\n")[0].strip()
        res["assistant"] = {"name": name, "role": "Assistant du Tribunal"}

    return res


def extract_section9_representation(text: str) -> Dict[str, List[Dict]]:
    """
    Extrait la section 9 Représentation des Parties, avec :
    - Pour les Demanderesses
    - Pour la Défenderesse
    Retourne des blocs avec personnes + organisations + adresses.
    """
    res = {"claimants": [], "respondent": []}

    sec = re.search(
        r"9\.\s*Repr[ée]sentation des Parties(?P<body>.+?)(10\.|R[ée]partition des frais)",
        text,
        flags=re.S,
    )
    if not sec:
        return res

    body = sec.group("body")

    # On isole les deux sous-blocs
    m_cl = re.search(
        r"Pour les Demanderesses(?P<cl>.+?)(Pour la D[ée]fenderesse|$)",
        body,
        flags=re.S,
    )
    m_resp = re.search(
        r"Pour la D[ée]fenderesse(?P<resp>.+)$",
        body,
        flags=re.S,
    )

    if m_cl:
        res["claimants"] = parse_representation_block(
            m_cl.group("cl").strip(), side="Claimant"
        )

    if m_resp:
        res["respondent"] = parse_representation_block(
            m_resp.group("resp").strip(), side="Respondent"
        )

    return res


def parse_representation_block(block: str, side: str) -> List[Dict]:
    """
    Parser heuristique pour des blocs du type :

    Me X
    Me Y
    Cabinet Z
    Adresse...

    et

    Me A
    Me B
    Ouerfelli Attorneys Counsels
    Immeuble ...
    et
    Me C
    Me D
    Anima Dispute Resolution
    Adresse...
    et
    Direction Générale du Contentieux de l'Etat
    Adresse...
    """
    lines = [l.strip() for l in block.split("\n") if l.strip()]
    # On explose aussi sur " et " en début de ligne pour cette doc
    # (souvent "et Me Jacob Grierson")
    flat = []
    for l in lines:
        # coupe début "et "
        l = re.sub(r"^et\s+", "", l)
        flat.append(l)

    entries = []
    current_people = []
    current_org = None
    current_addr_lines = []

    def flush_entry():
        nonlocal current_people, current_org, current_addr_lines
        if not current_people and not current_org:
            current_addr_lines = []
            return
        entry = {
            "side": side,
            "persons": current_people[:],
            "organization": current_org,
            "address": ", ".join(current_addr_lines) if current_addr_lines else None,
        }
        entries.append(entry)
        current_people = []
        current_org = None
        current_addr_lines = []

    for l in flat:
        # Personne : commence souvent par "Me " ou "Mme " ou "M. "
        if re.match(r"^(Me|Mme|M\.)\s", l):
            # si une org/adresse était en cours, on flush
            if current_org or current_addr_lines:
                flush_entry()
            current_people.append(l)
        # Organisation typique : pas de préfixe Me/Mme, souvent contient "Attorneys", "Resolution",
        # "Direction", "Ministre" etc.
        elif current_org is None and not re.match(r"^\d", l):
            # heuristique : si on n'a pas encore mis d'org, on la prend ici
            current_org = l
        else:
            # adresse (ou suite de l’org, mais dans cet exemple c’est une adresse)
            current_addr_lines.append(l)

    flush_entry()
    return entries


def build_nodes_edges_from_op(
    text: str, case_id: str, doc_id: str
) -> Tuple[List[Dict], List[Dict]]:
    """
    Construit des nodes/edges à partir d'une Ordonnance de Procédure ICSID (OP1/OP2/...).

    - Crée un node Case
    - Crée des Person (membres du tribunal, secrétaire, assistant, counsels...)
    - Crée des Organization (cabinets, organes de l'État)
    - Lie tout ça au CASE_ID et au DOC_ID
    """
    tribunal = extract_tribunal_block(text)
    reps = extract_section9_representation(text)

    nodes: List[Dict] = []
    edges: List[Dict] = []
    seen_nodes = set()

    def add_node(node_id: str, label: str, ntype: str, role: str | None = None,
                 country: str | None = None, subtype: str | None = None):
        if node_id in seen_nodes:
            return
        nodes.append(
            {
                "id": node_id,
                "label": label,
                "type": ntype,   # Person / Organization / Case
                "subtype": subtype,
                "country": country,
                "role": role,
                "source_doc": doc_id,
            }
        )
        seen_nodes.add(node_id)

    def add_edge(source: str, target: str, etype: str, role: str | None = None):
        edges.append(
            {
                "id": f"{source}__{etype}__{target}",
                "source": source,
                "target": target,
                "type": etype,
                "role": role,
                "case_id": case_id,
                "doc_id": doc_id,
            }
        )

    # Case node
    case_node_id = case_id
    add_node(case_node_id, case_id, "Case", subtype="ICSID", country="Tunisia")

    # Tribunal members
    for m in tribunal["members"]:
        name = m["name"]
        role = m["role"]
        pid = f"person::{slugify(name)}"
        add_node(pid, name, "Person", role=role)
        add_edge(pid, case_node_id, "ROLE_IN_CASE", role=role)

    # Secretary
    if tribunal["secretary"]:
        s = tribunal["secretary"]
        name = s["name"]
        role = s["role"]
        pid = f"person::{slugify(name)}"
        add_node(pid, name, "Person", role=role)
        add_edge(pid, case_node_id, "ROLE_IN_CASE", role=role)

    # Assistant
    if tribunal["assistant"]:
        a = tribunal["assistant"]
        name = a["name"]
        role = a["role"]
        pid = f"person::{slugify(name)}"
        add_node(pid, name, "Person", role=role)
        add_edge(pid, case_node_id, "ROLE_IN_CASE", role=role)

    # Representation blocks
    def handle_rep_entries(entries: List[Dict], side: str):
        for entry in entries:
            org_id = None
            is_state_body = False
            org_name = entry["organization"]

            if org_name:
                if any(
                    kw in org_name.lower()
                    for kw in ["direction gnrale du contentieux", "ministre de lindustrie"]
                ):
                    is_state_body = True
                subtype = "StateBody" if is_state_body else "Private"
                country = "Tunisia" if is_state_body else None
                org_id = f"org::{slugify(org_name)}"
                add_node(org_id, org_name, "Organization", subtype=subtype, country=country)

            for person_line in entry["persons"]:
                # on nettoie "Me " / "Mme "
                name = re.sub(r"^(Me|Mme|M\.)\s+", "", person_line).strip()
                pid = f"person::{slugify(name)}"
                add_node(pid, name, "Person", role="Counsel")

                # Person -> Org
                if org_id:
                    add_edge(pid, org_id, "MEMBER_OF", role="Counsel")

                # Person -> Case
                add_edge(pid, case_node_id, "REPRESENTS_PARTY", role=side)

            # Org -> Case (counsel of / state body)
            if org_id:
                role = side if not is_state_body else "StateBody"
                add_edge(org_id, case_node_id, "ORG_ROLE_IN_CASE", role=role)

    handle_rep_entries(reps["claimants"], side="Claimant")
    handle_rep_entries(reps["respondent"], side="Respondent")

    return nodes, edges