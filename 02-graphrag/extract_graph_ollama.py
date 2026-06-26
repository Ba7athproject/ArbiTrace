import csv
import re
import time
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI, APIError, APITimeoutError, APIConnectionError

# -----------------------------------------------------------------------------
# CONFIGURATION ET CHEMINS DYNAMIQUES
# -----------------------------------------------------------------------------
# Charge les variables d'environnement depuis le fichier .env (s'il existe)
load_dotenv()

# Déduction de la racine du projet : utilise la variable d'env, sinon le parent du parent du script
DEFAULT_BASE = Path(__file__).resolve().parent.parent
PROJECT_ROOT = Path(os.getenv("GR_ENQUETES_ROOT", str(DEFAULT_BASE)))

# Définition des répertoires relatifs à la racine
BASE_DIR = PROJECT_ROOT / "02-graphrag"
OUTPUT_DIR = BASE_DIR / "output"
CUSTOM_GRAPH_DIR = OUTPUT_DIR / "custom_graph"

# Création du dossier cible si inexistant (bonne pratique)
CUSTOM_GRAPH_DIR.mkdir(parents=True, exist_ok=True)

TEXT_UNITS_PATH = OUTPUT_DIR / "text_units.parquet"

# -----------------------------------------------------------------------------
# CONFIGURATION LLM
# -----------------------------------------------------------------------------
MAX_RETRIES = 3
REQUEST_TIMEOUT = 120  # secondes

# Config Ollama (proxy OpenAI-compatible)
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",  # valeur symbolique requise par le client
)

MODEL_NAME = "mistral-nemo:latest"

PROMPT_TEMPLATE = """
-Goal-
You are an expert in international investment arbitration and oil & gas disputes.
Given a legal or journalistic text related to oil concessions, investment disputes or arbitrations, and a list of entity types, identify:
1) all entities of those types that are clearly relevant to the dispute, and
2) all relationships among the identified entities that are clearly supported by the text.

Focus on precision over recall. If something is not clear, do not invent entities or relationships.

-Steps-
1. Identify all entities. From the text, extract only entities that are relevant to:
- Parties to the dispute (investor companies, State, State entities, national oil companies)
- Oil & gas assets (fields, concessions, blocks, licenses)
- Arbitration and legal proceedings (arbitral institutions, tribunals, arbitrators, counsel, law firms)
- Financial aspects (amounts claimed, compensation, damages, interests)
- Key procedural events (registration, constitution of tribunal, hearings, procedural orders)

For each identified entity, extract the following information:
- entity_name: Name of the entity, capitalized and normalized (e.g. "ZENITH ENERGY AFRICA LTD.", "REPUBLIC OF TUNISIA", "ICSID CASE ARB/23/18", "ARBITRAGE CIRDI ARB/23/18")
- entity_type: One of the following types: [ORGANIZATION,PERSON,GEO,EVENT]
- entity_description: A concise but comprehensive description of the entity's role, attributes and activities in the dispute
  (for example, explicitly mention if the arbitration is before ICSID/CIRDI, and the case number if available)

Format each entity as:
("entity"<|><entity_name><|><entity_type><|><entity_description>)

2. Identify relationships. From the entities identified in step 1, identify all pairs of (source_entity, target_entity) that are clearly related to each other in the context of the dispute.

Consider especially the following relationship patterns:
- INVESTOR_STATE_RELATION: investor vs State in an arbitration (e.g. "is claimant against", "is respondent in")
- DISPUTE_RELATION: entity is a party to a specific arbitration case (e.g. "is claimant in ICSID/CIRDI Case ARB/23/18", "is respondent in ICSID/CIRDI Case ARB/23/18")
- ASSET_RELATION: links between entities and oil & gas assets (e.g. "operates concession", "holds interest in field")
- AMOUNT_RELATION: links between entities and amounts (e.g. "claims USD X in damages", "seeks compensation of Y")
- PROCEDURAL_ROLE_RELATION: roles in the tribunal (e.g. "presiding arbitrator", "arbitrator appointed by claimant", "arbitrator appointed by respondent")
- COUNSEL_RELATION: counsel or law firms representing a party (e.g. "counsel for claimant", "counsel for respondent")
- PROCEDURAL_EVENT_RELATION: links between entities and key procedural steps (e.g. "filed memorial on the merits on [date]", "tribunal issued Procedural Order No. X on [date]")

For each pair of related entities, extract:
- source_entity: name of the source entity, exactly as identified in step 1
- target_entity: name of the target entity, exactly as identified in step 1
- relationship_description: short explanation in English of the relationship, including dates, amounts and explicit references to ICSID/CIRDI case numbers if clearly mentioned
- relationship_strength: numeric score from 1 to 10 indicating strength of the relationship (10 = explicitly stated and central to the dispute; 1 = weak but clearly mentioned)

Format each relationship as:
("relationship"<|><source_entity><|><target_entity><|><relationship_description><|><relationship_strength>)

3. Return output in English as a single list of all the entities and relationships identified in steps 1 and 2.
Use **##** as the list delimiter between each entity or relationship.

4. Be conservative:
- Do NOT infer or guess relationships that are not clearly supported by the text.
- If a relationship type is ambiguous, describe it neutrally (e.g. "is involved in the same arbitration proceedings as").
- If the text only lists procedural steps (dates and orders), you can still create EVENT entities (e.g. "PROCEDURAL ORDER NO. 5") and PROCEDURAL_EVENT_RELATION.

5. When finished, output <|COMPLETE|>

######################
-Real Data-
######################
Entity_types: ORGANIZATION,PERSON,GEO,EVENT
Text:
{input_text}
######################
Output:
"""

ENTITY_RE = re.compile(
    r'\("entity"<\|>(.*?)<\|>(.*?)<\|>(.*?)\)',
    re.DOTALL,
)

REL_RE = re.compile(
    r'\("relationship"<\|>(.*?)<\|>(.*?)<\|>(.*?)<\|>(.*?)\)',
    re.DOTALL,
)

# -----------------------------------------------------------------------------
# FONCTIONS NOYAU
# -----------------------------------------------------------------------------
def call_ollama(text: str) -> str:
    """
    Appelle l'API locale Ollama avec une gestion d'erreurs granulaire.
    """
    last_err = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {
                        "role": "system",
                        "content": "You extract structured entities and relationships from legal and oil & gas arbitration texts.",
                    },
                    {
                        "role": "user",
                        "content": PROMPT_TEMPLATE.format(input_text=text),
                    },
                ],
                stream=False,
                timeout=REQUEST_TIMEOUT,
            )
            return resp.choices[0].message.content
            
        except APITimeoutError as e:
            print(f"[call_ollama] ⚠️ Timeout (Tentative {attempt}/{MAX_RETRIES}): Le modèle a mis plus de {REQUEST_TIMEOUT}s à répondre.")
            last_err = e
        except APIConnectionError as e:
            print(f"[call_ollama] 🛑 Erreur de connexion (Tentative {attempt}/{MAX_RETRIES}): Ollama est-il démarré ? ({e})")
            last_err = e
            time.sleep(5) # Attente plus longue si le service est down
        except APIError as e:
            err_msg = str(e).lower()
            # Détection d'un dépassement de la fenêtre de contexte
            if "context window" in err_msg or "length" in err_msg or "tokens" in err_msg:
                print(f"[call_ollama] ❌ Dépassement de contexte (Tentative {attempt}/{MAX_RETRIES}): Le chunk est trop large pour la fenêtre de contexte de {MODEL_NAME}.")
            else:
                print(f"[call_ollama] ❌ Erreur API Ollama (Tentative {attempt}/{MAX_RETRIES}): {e}")
            last_err = e
        except Exception as e:
            print(f"[call_ollama] ❌ Erreur inattendue (Tentative {attempt}/{MAX_RETRIES}): {e}")
            last_err = e
            
        # Backoff avant la prochaine tentative (sauf si c'est la dernière)
        if attempt < MAX_RETRIES:
            print(f"-> Nouvelle tentative dans {5 * attempt} secondes...")
            time.sleep(5 * attempt)
            
    # Si on arrive ici, toutes les tentatives ont échoué
    raise last_err


def parse_output(raw: str):
    entities = []
    relations = []

    if "<|COMPLETE|>" in raw:
        raw = raw.split("<|COMPLETE|>")[0]

    for m in ENTITY_RE.finditer(raw):
        name = m.group(1).strip()
        etype = m.group(2).strip()
        desc = m.group(3).strip()
        entities.append(
            {
                "entity_name": name,
                "entity_type": etype,
                "entity_description": desc,
            }
        )

    for m in REL_RE.finditer(raw):
        src = m.group(1).strip()
        tgt = m.group(2).strip()
        desc = m.group(3).strip()
        strength = m.group(4).strip()
        relations.append(
            {
                "source_entity": src,
                "target_entity": tgt,
                "relationship_description": desc,
                "relationship_strength": strength,
            }
        )

    return entities, relations


def main():
    print(f"Chargement des unités de texte depuis : {TEXT_UNITS_PATH}")
    if not TEXT_UNITS_PATH.exists():
        print("Erreur : Le fichier text_units.parquet est introuvable. Avez-vous lancé la phase de chunking ?")
        return
        
    df_units = pd.read_parquet(TEXT_UNITS_PATH)
    print("Loaded text_units:", df_units.shape)

    all_entities = {}
    all_relations = []

    MAX_UNITS = 25  # traite seulement les 25 premiers chunks

    for idx, row in df_units.iterrows():
        if idx >= MAX_UNITS:
            print(f"Reached MAX_UNITS={MAX_UNITS}, stopping.")
            break

        text = row["text"]
        print(f"\n=== Processing text_unit {idx} (n_tokens={row['n_tokens']}) ===")

        if not isinstance(text, str) or len(text.strip()) < 50:
            print("Skipping (too short)")
            continue

        try:
            raw = call_ollama(text)
        except Exception as e:
            print(f"[main] Skipping text_unit {idx} due to persistent error: {e}")
            continue

        entities, relations = parse_output(raw)
        print(f"  -> found {len(entities)} entities, {len(relations)} relations")

        for e in entities:
            key = (e["entity_name"], e["entity_type"])
            if key not in all_entities:
                all_entities[key] = e

        all_relations.extend(relations)

    entities_list = list(all_entities.values())
    entities_csv = CUSTOM_GRAPH_DIR / "entities_mistral_nemo.csv"
    rels_csv = CUSTOM_GRAPH_DIR / "relations_mistral_nemo.csv"

    print(f"\nWriting {len(entities_list)} entities to {entities_csv}")
    with entities_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["entity_name", "entity_type", "entity_description"],
        )
        writer.writeheader()
        for e in entities_list:
            writer.writerow(e)

    print(f"Writing {len(all_relations)} relations to {rels_csv}")
    with rels_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "source_entity",
                "target_entity",
                "relationship_description",
                "relationship_strength",
            ],
        )
        writer.writeheader()
        for r in all_relations:
            writer.writerow(r)

    print("Done.")


if __name__ == "__main__":
    main()