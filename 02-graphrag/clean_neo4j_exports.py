import re
from pathlib import Path

import pandas as pd

BASE_DIR = Path(r"E:\gr_enquetes\02-graphrag")
CUSTOM_GRAPH_DIR = BASE_DIR / "output" / "custom_graph"

NODES_IN = CUSTOM_GRAPH_DIR / "nodes_neo4j.csv"
EDGES_IN = CUSTOM_GRAPH_DIR / "edges_neo4j.csv"

NODES_OUT = CUSTOM_GRAPH_DIR / "nodes_neo4j_clean.csv"
EDGES_OUT = CUSTOM_GRAPH_DIR / "edges_neo4j_clean.csv"


def hard_normalize_id(s: str) -> str:
    """
    Normalisation agressive des IDs de nœuds / endpoints pour fusionner les doublons :
    - supprime guillemets, virgules finales, chevrons, <|...,
    - majuscules,
    - trim.
    """
    if not isinstance(s, str):
        return ""
    x = s.strip()

    # enlever les préfixes/suffixes bizarres
    x = x.replace("<|", "")
    x = x.strip('<>"')

    # cas """ZENITH ENERGY AFRICA LTD."","
    x = re.sub(r'^"+', "", x)
    x = re.sub(r'"+$', "", x)
    x = x.strip(" ,")

    return x.upper()


def clean_node_description(desc: str) -> str:
    """Nettoie les descriptions trop verbeuses (coupe les triples guillemets, les > de fin, etc.)."""
    if not isinstance(desc, str):
        return ""
    d = desc

    # couper aux triples guillemets
    if '"""' in d:
        d = d.split('"""')[0]
    # couper aux ">" isolés en fin de bloc
    d = d.replace('>"', "").replace(">\"", "")
    d = d.strip()

    return d


def clean_nodes(nodes: pd.DataFrame) -> pd.DataFrame:
    # 1) normaliser les id/name
    nodes["id_norm"] = nodes["id"].apply(hard_normalize_id)
    nodes["name_norm"] = nodes["name"].apply(hard_normalize_id)

    # 2) choisir une clé unique : id_norm
    # si plusieurs lignes ont le même id_norm, on garde la première non vide de description
    grouped = []
    for key, grp in nodes.groupby("id_norm"):
        # label : on choisit le label le plus spécifique (non "Other" si possible)
        labels = [l for l in grp["label"].unique() if l != "Other"]
        label = labels[0] if labels else grp["label"].iloc[0]

        # description : première non vide après nettoyage
        desc = ""
        for d in grp["description"]:
            d_clean = clean_node_description(d)
            if d_clean:
                desc = d_clean
                break

        grouped.append(
            {
                "id": key,
                "name": key,
                "label": label,
                "description": desc,
            }
        )

    clean = pd.DataFrame(grouped)

    # 3) filtrer les nœuds clairement corrompus (IDs vides)
    clean = clean[clean["id"].str.len() > 0]

    return clean


def clean_edges(edges: pd.DataFrame, valid_ids: set[str]) -> pd.DataFrame:
    # 1) normaliser les endpoints
    edges["source_id"] = edges["source_id"].apply(hard_normalize_id)
    edges["target_id"] = edges["target_id"].apply(hard_normalize_id)

    # 2) garder seulement les arêtes avec des nœuds valides
    edges = edges[edges["source_id"].isin(valid_ids) & edges["target_id"].isin(valid_ids)]

    # 3) nettoyer descriptions pseudo‑types "<INVESTOR_STATE_RELATION>"
    def clean_desc(d: str) -> str:
        if not isinstance(d, str):
            return ""
        x = d.strip()
        x = x.strip('<>"')
        # si la description est exactement un type symbolique, on la vide
        if x in [
            "INVESTOR_STATE_RELATION",
            "DISPUTE_RELATION",
            "PROCEDURAL_EVENT_RELATION",
            "ASSET_RELATION",
            "AMOUNT_RELATION",
        ]:
            return ""
        if x.startswith("<INVESTOR_STATE_RELATION>"):
            return x.replace("<INVESTOR_STATE_RELATION>", "").lstrip(" ,:-")
        if x.startswith("<DISPUTE_RELATION>"):
            return x.replace("<DISPUTE_RELATION>", "").lstrip(" ,:-")
        if x.startswith("<PROCEDURAL_EVENT_RELATION>"):
            return x.replace("<PROCEDURAL_EVENT_RELATION>", "").lstrip(" ,:-")
        return x

    edges["description"] = edges["description"].apply(clean_desc)

    # 4) corriger quelques types aberrants simples
    def fix_type(row):
        t = row["type"]
        desc = str(row["description"]).upper()
        src = row["source_id"]
        tgt = row["target_id"]

        # tribunaux -> arbitrator relations
        if "ARBITRAL TRIBUNAL" in src and "ARBITRATOR APPOINTED BY CLAIMANT" in desc:
            return "ARBITRATOR_IN"
        if "ARBITRAL TRIBUNAL" in src and "ARBITRATOR APPOINTED BY RESPONDENT" in desc:
            return "ARBITRATOR_IN"

        # investor-state relations: garder INVESTOR_STATE_RELATION si type non vide
        if "INVESTOR_STATE_RELATION" in t:
            return "INVESTOR_STATE_RELATION"

        return t

    edges["type"] = edges.apply(fix_type, axis=1)

    # 5) supprimer les doublons exacts
    edges = edges.drop_duplicates(
        subset=["source_id", "target_id", "type", "description", "strength"]
    )

    return edges


def main():
    print(f"Reading {NODES_IN}")
    nodes = pd.read_csv(NODES_IN)

    print(f"Reading {EDGES_IN}")
    edges = pd.read_csv(EDGES_IN)

    print("Cleaning nodes...")
    nodes_clean = clean_nodes(nodes)
    valid_ids = set(nodes_clean["id"].tolist())
    print(f"Nodes after cleaning: {nodes_clean.shape[0]}")

    print("Cleaning edges...")
    edges_clean = clean_edges(edges, valid_ids)
    print(f"Edges after cleaning: {edges_clean.shape[0]}")

    print(f"Writing cleaned nodes to {NODES_OUT}")
    nodes_clean.to_csv(NODES_OUT, index=False, encoding="utf-8")

    print(f"Writing cleaned edges to {EDGES_OUT}")
    edges_clean.to_csv(EDGES_OUT, index=False, encoding="utf-8")

    print("Done.")


if __name__ == "__main__":
    main()