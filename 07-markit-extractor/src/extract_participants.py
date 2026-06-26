import re
from collections import defaultdict  # actuellement non utilisé, mais laissé si besoin

STATE_ID = "RÉPUBLIQUE TUNISIENNE"
STATE_NAME = "RÉPUBLIQUE TUNISIENNE"

TITLE_PATTERNS = [
    "Participants au nom des Demanderesses",
    "Participants au nom de la Défenderesse",
]

CIVILITY_PATTERN = re.compile(r"^(Me|M\.|Mme)\s+", re.IGNORECASE)


def normalize_name(raw_name: str) -> str:
    name = raw_name.strip()
    name = CIVILITY_PATTERN.sub("", name)
    return name.strip()


def slugify_id(prefix: str, value: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9]+", "_", value.lower()).strip("_")
    return f"{prefix}_{base}" if base else prefix


def get_or_create_node(nodes_by_key, label, key, **props):
    node = nodes_by_key.get((label, key))
    if node is None:
        node = {"id": key, "label": label}
        node.update(props)
        nodes_by_key[(label, key)] = node
    else:
        # compléter les props si besoin
        for k, v in props.items():
            if k not in node or not node[k]:
                node[k] = v
    return node


def add_edge(edges, source_id, target_id, rel_type, **props):
    if not source_id or not target_id:
        return
    edge = {
        "source": source_id,
        "target": target_id,
        "type": rel_type,
    }
    edge.update(props)
    # On peut éviter les doublons si besoin :
    if edge not in edges:
        edges.append(edge)


def extract_participants_and_counsels(text: str, existing_nodes=None, existing_edges=None):
    """
    Parse un contenu de type DS19339 (Ordonnance de Procédure n°1),
    extrait participants et conseils des deux côtés.
    Retourne (nodes, edges) où nodes est une liste de dicts et edges une liste de dicts.
    """
    nodes_by_key = {}
    edges = list(existing_edges) if existing_edges is not None else []
    if existing_nodes:
        for n in existing_nodes:
            nodes_by_key[(n.get("label"), n.get("id"))] = n

    lines = text.splitlines()

    # repère les indices de début des blocs "Participants au nom de..."
    starts = []
    for i, line in enumerate(lines):
        for pat in TITLE_PATTERNS:
            if pat in line:
                starts.append((pat, i))

    for title, start_idx in starts:
        if "Demanderesses" in title:
            party_id = "CLAIMANTS_ARBITRATION_PARTY"
            party_name = "Demanderesses"
            party_role = "claimant"
        else:
            party_id = STATE_ID  # "RÉPUBLIQUE TUNISIENNE"
            party_name = STATE_NAME
            party_role = "respondent"

        party_node = get_or_create_node(
            nodes_by_key,
            label="Party",
            key=party_id,
            name=party_name,
            role=party_role,
        )

        # parcourir les lignes après le titre
        idx = start_idx + 1
        while idx < len(lines):
            line = lines[idx].strip()
            idx += 1

            # arrêt si ligne vide ou nouveau bloc / titre
            if not line:
                break
            if line.endswith(":") and "Participants au nom" in line:
                break
            # ignorer les séparateurs / titres de page
            if line.startswith("Zenith Energy Africa") or "Ordonnance de Procédure" in line:
                continue

            # on attend: "<Nom>, <Affiliation / Rôle>"
            if "," not in line:
                continue

            raw_name, raw_aff = line.split(",", 1)
            name = normalize_name(raw_name)
            aff = raw_aff.strip()

            if not name:
                continue

            # création du node Person
            person_id = slugify_id("person", name)
            person_node = get_or_create_node(
                nodes_by_key,
                label="Person",
                key=person_id,
                name=name,
            )

            # rôle en fonction de l’affiliation
            aff_lower = aff.lower()
            is_representant = "représentant" in aff_lower
            is_state_body = any(
                kw in aff_lower
                for kw in [
                    "ministère",
                    "direction générale",
                    "contentieux de l'état",
                    "contentieux de l’etat",
                ]
            )

            if is_representant:
                # représentant de la partie
                add_edge(
                    edges,
                    person_node["id"],
                    party_node["id"],
                    "REPRESENTATIVE_OF",
                    raw_affiliation=aff,
                )
            elif is_state_body:
                # org publique + lien vers la République
                org_id = slugify_id("org", aff)
                org_node = get_or_create_node(
                    nodes_by_key,
                    label="Organization",
                    key=org_id,
                    name=aff,
                    kind="state_body",
                )
                add_edge(edges, person_node["id"], org_node["id"], "MEMBER_OF")
                add_edge(edges, org_node["id"], party_node["id"], "PART_OF_STATE")
            else:
                # cabinet / organisation privée (par défaut : law firm)
                org_id = slugify_id("org", aff)
                org_node = get_or_create_node(
                    nodes_by_key,
                    label="Organization",
                    key=org_id,
                    name=aff,
                    kind="law_firm",
                )
                add_edge(edges, person_node["id"], org_node["id"], "MEMBER_OF")
                # counsel de la partie correspondante
                add_edge(
                    edges,
                    person_node["id"],
                    party_node["id"],
                    "COUNSEL_OF",
                    raw_affiliation=aff,
                )

        # fin d’un bloc, on continue au suivant

    nodes = list(nodes_by_key.values())
    return nodes, edges