import re
from pathlib import Path

import pandas as pd

BASE_DIR = Path(r"E:\gr_enquetes\02-graphrag")
CUSTOM_GRAPH_DIR = BASE_DIR / "output" / "custom_graph"

NODES_IN = CUSTOM_GRAPH_DIR / "nodes_neo4j.csv"
EDGES_IN = CUSTOM_GRAPH_DIR / "edges_neo4j.csv"

NODES_OUT = CUSTOM_GRAPH_DIR / "nodes_final.csv"
EDGES_OUT = CUSTOM_GRAPH_DIR / "edges_final.csv"


def hard_id(name: str) -> str:
    """
    ID canonique agressif pour fusionner :
    - supprime guillemets, chevrons, virgules finales,
    - majuscules,
    - trim.
    """
    if not isinstance(name, str):
        return ""
    s = name.strip()

    # enlever préfixes/suffixes """..."""
    s = s.strip('"')
    s = s.strip()

    # enlever éventuelles virgules finales
    s = s.rstrip(",")

    # enlever <| et chevrons
    s = s.replace("<|", "")
    s = s.strip("<>")

    return s.upper()


def clean_text(desc: str) -> str:
    """Nettoyage simple des descriptions : enlève triples guillemets, > en fin, etc."""
    if not isinstance(desc, str):
        return ""
    d = desc.strip()

    # couper aux triples guillemets
    if '"""' in d:
        d = d.split('"""')[0]

    # enlever > solitaires en fin
    d = d.replace('>"', "").replace(">\"", "").strip()

    return d


def unify_nodes(nodes: pd.DataFrame) -> pd.DataFrame:
    # Ajoute une clé canonique
    nodes["canon"] = nodes["id"].apply(hard_id)

    grouped = []
    for cid, grp in nodes.groupby("canon"):
        # label : privilégier non "Other"
        labels = [l for l in grp["label"].unique() if l != "Other"]
        label = labels[0] if labels else grp["label"].iloc[0]

        # description : première non vide nettoyée
        desc = ""
        for d in grp["description"]:
            d_clean = clean_text(d)
            if d_clean:
                desc = d_clean
                break

        grouped.append(
            {
                "id": cid,
                "name": cid,
                "label": label,
                "description": desc,
            }
        )

    out = pd.DataFrame(grouped)
    out = out[out["id"].str.len() > 0]

    return out


def clean_edges(edges: pd.DataFrame, valid_ids: set[str]) -> pd.DataFrame:
    # normaliser endpoints avec le même hard_id
    edges["source_id"] = edges["source_id"].apply(hard_id)
    edges["target_id"] = edges["target_id"].apply(hard_id)

    # filtrer sur nœuds valides
    edges = edges[
        edges["source_id"].isin(valid_ids) & edges["target_id"].isin(valid_ids)
    ]

    # nettoyer description
    edges["description"] = edges["description"].apply(clean_text)

    # supprimer doublons exacts
    edges = edges.drop_duplicates(
        subset=["source_id", "target_id", "type", "description", "strength"]
    )

    return edges


def main():
    print(f"Reading {NODES_IN}")
    nodes = pd.read_csv(NODES_IN)

    print(f"Reading {EDGES_IN}")
    edges = pd.read_csv(EDGES_IN)

    print("Unifying nodes...")
    nodes_final = unify_nodes(nodes)
    valid_ids = set(nodes_final["id"].tolist())
    print(f"Nodes_final: {nodes_final.shape[0]}")

    print("Cleaning edges...")
    edges_final = clean_edges(edges, valid_ids)
    print(f"Edges_final: {edges_final.shape[0]}")

    print(f"Writing {NODES_OUT}")
    nodes_final.to_csv(NODES_OUT, index=False, encoding="utf-8")

    print(f"Writing {EDGES_OUT}")
    edges_final.to_csv(EDGES_OUT, index=False, encoding="utf-8")

    print("Done.")


if __name__ == "__main__":
    main()