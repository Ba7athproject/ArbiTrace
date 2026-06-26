import re
import os
import yaml
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

# -----------------------------------------------------------------------------
# CONFIGURATION ET CHEMINS DYNAMIQUES
# -----------------------------------------------------------------------------
load_dotenv()

DEFAULT_BASE = Path(__file__).resolve().parent.parent
PROJECT_ROOT = Path(os.getenv("GR_ENQUETES_ROOT", str(DEFAULT_BASE)))

BASE_DIR = PROJECT_ROOT / "02-graphrag"
CUSTOM_GRAPH_DIR = BASE_DIR / "output" / "custom_graph"
CONFIG_DIR = BASE_DIR / "config"

ENT_PATH = CUSTOM_GRAPH_DIR / "entities_mistral_nemo.csv"
REL_PATH = CUSTOM_GRAPH_DIR / "relations_mistral_nemo.csv"

OUT_NODES = CUSTOM_GRAPH_DIR / "nodes_neo4j.csv"
OUT_EDGES = CUSTOM_GRAPH_DIR / "edges_neo4j.csv"

# -----------------------------------------------------------------------------
# CHARGEMENT DES REGLES DE NORMALISATION (YAML)
# -----------------------------------------------------------------------------
CONFIG_FILE = CONFIG_DIR / "normalization_rules.yaml"

def load_normalization_rules() -> dict:
    """Charge les règles depuis le YAML. Fournit un fallback vide si le fichier n'existe pas."""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    print(f"⚠️ Avertissement : Le fichier de config {CONFIG_FILE} est introuvable. Utilisation des règles par défaut.")
    return {}

RULES = load_normalization_rules()
TYPO_CORRECTIONS = RULES.get("typo_corrections", {})
HEURISTICS = RULES.get("type_heuristics", {})
REL_TYPE_KEYWORDS = RULES.get("relation_keywords", {
    "INVESTOR_STATE_RELATION": "INVESTOR_STATE_RELATION",
    "DISPUTE_RELATION": "DISPUTE_RELATION",
    "ASSET_RELATION": "ASSET_RELATION",
    "AMOUNT_RELATION": "AMOUNT_RELATION",
    "PROCEDURAL_ROLE_RELATION": "PROCEDURAL_ROLE_RELATION",
    "COUNSEL_RELATION": "COUNSEL_RELATION",
    "PROCEDURAL_EVENT_RELATION": "PROCEDURAL_EVENT_RELATION",
})

# -----------------------------------------------------------------------------
# FONCTIONS DE NETTOYAGE ET NORMALISATION
# -----------------------------------------------------------------------------

def normalize_name(name: str) -> str:
    """
    Normalise un nom d'entité :
    - supprime guillemets / chevrons extérieurs,
    - trim,
    - met en majuscules,
    - applique les corrections typographiques du YAML.
    """
    if not isinstance(name, str):
        return ""
    n = name.strip()

    # retirer guillemets simples / doubles autour
    if (n.startswith('"') and n.endswith('"')) or (n.startswith("'") and n.endswith("'")):
        n = n[1:-1].strip()
    # retirer chevrons autour
    if n.startswith("<") and n.endswith(">"):
        n = n[1:-1].strip()

    n_up = n.upper()

    # Application dynamique des corrections depuis le YAML
    for wrong_term, correct_term in TYPO_CORRECTIONS.items():
        n_up = n_up.replace(wrong_term, correct_term)

    return n_up


def normalize_type(raw_type: str, name: str = "") -> str:
    """
    Mappe les types retournés par le LLM vers des labels Neo4j,
    avec des heuristiques basées sur le nom si le type est douteux (via YAML).
    """
    if isinstance(raw_type, str):
        t = raw_type.strip().upper()
        t = t.strip("<>\"' ")
    else:
        t = ""

    # Si le type explicite est présent
    if "PERSON" in t:
        return "Person"
    if "GEO" in t:
        return "Location"
    if "EVENT" in t:
        return "Event"
    if "ORG" in t or "COMPANY" in t:
        return "Organization"

    # Heuristiques sur le nom basées sur la config YAML
    n = (name or "").upper()

    prefixes_person = HEURISTICS.get("person_prefixes", [])
    if any(n.startswith(prefix) for prefix in prefixes_person):
        return "Person"
        
    keywords_person = HEURISTICS.get("person_keywords", [])
    if any(kw in n for kw in keywords_person):
        return "Person"

    keywords_event = HEURISTICS.get("event_keywords", [])
    if any(kw in n for kw in keywords_event):
        return "Event"

    keywords_loc = HEURISTICS.get("location_keywords", [])
    if any(kw in n for kw in keywords_loc):
        return "Location"

    keywords_org = HEURISTICS.get("organization_keywords", [])
    if any(kw in n for kw in keywords_org):
        return "Organization"

    return "Other"


def normalize_strength(val) -> int:
    """
    Extrait un entier entre 1 et 10 à partir d'une valeur éventuellement bruitée.
    """
    if pd.isna(val):
        return 5
    s = str(val).strip("<>")

    m = re.search(r"\d+", s)
    if not m:
        return 5
    num = int(m.group(0))
    if num < 1:
        return 1
    if num > 10:
        return 10
    return num


def clean_description(desc: str) -> str:
    """
    Nettoie la description en coupant aux marqueurs de bruit évidents.
    """
    if not isinstance(desc, str):
        return ""
    d = desc

    markers = ["**##**", '(""entity""', '("entity"', '("relationship"', "<|>"]
    for marker in markers:
        if marker in d:
            d = d.split(marker)[0]
    return d.strip()


def build_nodes(ents: pd.DataFrame, rels: pd.DataFrame) -> pd.DataFrame:
    """Construit une table de nœuds unique."""
    nodes = {}

    # 1) Entités principales
    for _, row in ents.iterrows():
        raw_name = row.get("entity_name", "")
        raw_type = row.get("entity_type", "")
        desc = clean_description(row.get("entity_description", ""))

        name = normalize_name(raw_name)
        if not name:
            continue

        label = normalize_type(raw_type, name=name)

        if name not in nodes:
            nodes[name] = {
                "id": name,
                "name": name,
                "label": label,
                "description": desc,
            }

    # 2) Noms présents dans les relations (au cas où)
    for _, row in rels.iterrows():
        for col in ["source_entity", "target_entity"]:
            raw_name = row.get(col, "")
            name = normalize_name(raw_name)
            if not name:
                continue
            if name not in nodes:
                nodes[name] = {
                    "id": name,
                    "name": name,
                    "label": normalize_type("", name=name),
                    "description": "",
                }

    df_nodes = pd.DataFrame(nodes.values())
    return df_nodes


def extract_relation_type_and_text(raw_desc: str) -> tuple[str, str]:
    """
    Extrait un type symbolique de la description en se basant sur le YAML.
    """
    if not isinstance(raw_desc, str):
        return "", ""

    d = raw_desc.strip()
    d_clean = d.strip('<>"')

    found_type = ""
    for key in REL_TYPE_KEYWORDS:
        if key in d_clean:
            found_type = REL_TYPE_KEYWORDS[key]
            break

    if found_type:
        text = d_clean.replace(found_type, "")
        text = text.replace(f"<{found_type}>", "")
        text = re.sub(r'^[\s,:-]+', "", text)
        text = text.strip()
        return found_type, text

    if d_clean in REL_TYPE_KEYWORDS:
        return REL_TYPE_KEYWORDS[d_clean], ""

    return "", d_clean


def infer_relation_type_from_text(text: str) -> str:
    """Fallback heuristique."""
    t = text.upper()

    if "INVESTOR_STATE_RELATION" in t:
        return "INVESTOR_STATE_RELATION"
    if "DISPUTE_RELATION" in t:
        return "DISPUTE_RELATION"
    if "PROCEDURAL_EVENT_RELATION" in t:
        return "PROCEDURAL_EVENT_RELATION"

    if "CLAIMANT" in t and "RESPONDENT" in t:
        return "INVESTOR_STATE_RELATION"
    if "CLAIMANT" in t or "IS CLAIMANT AGAINST" in t:
        return "CLAIMANT_AGAINST"
    if "RESPONDENT" in t or "DEFENDANT" in t:
        return "RESPONDENT_IN"
    if "COUNSEL" in t or "LAW FIRM" in t or "REPRESENTS" in t:
        return "COUNSEL_OF"
    if "ARBITRATOR" in t or "PRESIDING" in t:
        return "ARBITRATOR_IN"
    if "PROCEDURAL ORDER" in t or "ORDONNANCE DE PROCÉDURE" in t:
        return "PROCEDURAL_STEP"
    if "HEARING" in t:
        return "PROCEDURAL_EVENT_RELATION"
    if "ARBITRATION" in t or "CIRDI" in t or "ICSID" in t:
        return "DISPUTE_RELATION"

    return "RELATED_TO"


def build_edges(rels: pd.DataFrame) -> pd.DataFrame:
    """Construit la table des arêtes pour Neo4j."""
    edges = []

    for _, row in rels.iterrows():
        raw_src = row.get("source_entity", "")
        raw_tgt = row.get("target_entity", "")
        raw_desc = row.get("relationship_description", "")
        raw_strength = row.get("relationship_strength", "")

        src = normalize_name(raw_src)
        tgt = normalize_name(raw_tgt)
        if not src or not tgt:
            continue

        strength = normalize_strength(raw_strength)

        rel_type, cleaned_desc = extract_relation_type_and_text(raw_desc)

        if not rel_type:
            rel_type = infer_relation_type_from_text(cleaned_desc)

        description = cleaned_desc or str(raw_desc).strip()

        edges.append(
            {
                "source_id": src,
                "target_id": tgt,
                "type": rel_type,
                "description": description,
                "strength": strength,
            }
        )

    df_edges = pd.DataFrame(edges)
    return df_edges


def main():
    print("="*50)
    print(" DÉMARRAGE DE LA NORMALISATION DU GRAPHE")
    print("="*50)
    print(f"📁 Fichier de configuration utilisé : {CONFIG_FILE}")
    print(f"📖 Lecture des entités depuis {ENT_PATH}")
    
    if not ENT_PATH.exists() or not REL_PATH.exists():
        print("❌ Erreur : Les fichiers CSV bruts (entities ou relations) sont introuvables. Lancez d'abord l'extraction Ollama.")
        return
        
    ents = pd.read_csv(ENT_PATH)

    print(f"🔗 Lecture des relations depuis {REL_PATH}")
    rels = pd.read_csv(REL_PATH)

    print("🏗️  Construction et normalisation des nœuds...")
    df_nodes = build_nodes(ents, rels)
    print(f"   -> {df_nodes.shape[0]} nœuds générés.")

    print("🕸️  Construction et normalisation des arêtes...")
    df_edges = build_edges(rels)
    print(f"   -> {df_edges.shape[0]} arêtes générées.")

    print(f"💾 Écriture des nœuds finaux vers {OUT_NODES}")
    df_nodes.to_csv(OUT_NODES, index=False, encoding="utf-8")

    print(f"💾 Écriture des arêtes finales vers {OUT_EDGES}")
    df_edges.to_csv(OUT_EDGES, index=False, encoding="utf-8")

    print("✅ Opération terminée avec succès.")


if __name__ == "__main__":
    main()