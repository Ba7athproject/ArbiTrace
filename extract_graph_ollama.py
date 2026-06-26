import csv
import json
import re
from pathlib import Path

import pandas as pd
from openai import OpenAI
from openai import APIError, APITimeoutError

MAX_RETRIES = 3
REQUEST_TIMEOUT = 120  # secondes

# Répertoires
BASE_DIR = Path(r"D:\gr_enquetes\02-graphrag")
OUTPUT_DIR = BASE_DIR / "output"
CUSTOM_GRAPH_DIR = OUTPUT_DIR / "custom_graph"
CUSTOM_GRAPH_DIR.mkdir(parents=True, exist_ok=True)

TEXT_UNITS_PATH = OUTPUT_DIR / "text_units.parquet"

# Config Ollama (proxy OpenAI-compatible déjà testé)
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",  # valeur symbolique
)

MODEL_NAME = "qwen3:14b"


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
- entity_name: Name of the entity, capitalized and normalized (e.g. "ZENITH ENERGY AFRICA LTD.", "REPUBLIC OF TUNISIA", "ICSID CASE ARB/23/18")
- entity_type: One of the following types: [ORGANIZATION,PERSON,GEO,EVENT]
- entity_description: A concise but comprehensive description of the entity's role, attributes and activities in the dispute

Format each entity as:
("entity"<|><entity_name><|><entity_type><|><entity_description>)

2. Identify relationships. From the entities identified in step 1, identify all pairs of (source_entity, target_entity) that are clearly related to each other in the context of the dispute.

Consider especially the following relationship patterns:
- INVESTOR_STATE_RELATION: investor vs State in an arbitration (e.g. "is claimant against", "is respondent in")
- DISPUTE_RELATION: entity is a party to a specific arbitration case (e.g. "is claimant in case ARB/23/18", "is respondent in case ARB/23/18")
- ASSET_RELATION: links between entities and oil & gas assets (e.g. "operates concession", "holds interest in field")
- AMOUNT_RELATION: links between entities and amounts (e.g. "claims USD X in damages", "seeks compensation of Y")
- PROCEDURAL_ROLE_RELATION: roles in the tribunal (e.g. "presiding arbitrator", "arbitrator appointed by claimant", "arbitrator appointed by respondent")
- COUNSEL_RELATION: counsel or law firms representing a party (e.g. "counsel for claimant", "counsel for respondent")
- PROCEDURAL_EVENT_RELATION: links between entities and key procedural steps (e.g. "filed memorial on the merits on [date]", "tribunal issued procedural order no. X on [date]")

For each pair of related entities, extract:
- source_entity: name of the source entity, exactly as identified in step 1
- target_entity: name of the target entity, exactly as identified in step 1
- relationship_description: short explanation in English of the relationship, including dates and amounts if clearly mentioned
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


def call_ollama(text: str) -> str:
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
        except (APITimeoutError, APIError, Exception) as e:
            last_err = e
            print(f"[call_ollama] Error on attempt {attempt}: {e}")
            # petit backoff
            time.sleep(5 * attempt)
    # si on arrive ici, tous les retries ont échoué
    raise last_err

def parse_output(raw: str):
    entities = []
    relations = []

    # On limite au texte avant <|COMPLETE|> pour éviter les bruitages
    if "<|COMPLETE|>" in raw:
        raw = raw.split("<|COMPLETE|>")[0]

    for m in ENTITY_RE.finditer(raw):
        name = m.group(1).strip()
        etype = m.group(2).strip()
        desc = m.group(3).strip()
        entities.append({
            "entity_name": name,
            "entity_type": etype,
            "entity_description": desc,
        })

    for m in REL_RE.finditer(raw):
        src = m.group(1).strip()
        tgt = m.group(2).strip()
        desc = m.group(3).strip()
        strength = m.group(4).strip()
        relations.append({
            "source_entity": src,
            "target_entity": tgt,
            "relationship_description": desc,
            "relationship_strength": strength,
        })

    return entities, relations


def main():
    df_units = pd.read_parquet(TEXT_UNITS_PATH)
    print("Loaded text_units:", df_units.shape)

    all_entities = {}
    all_relations = []

    # Ici, on peut limiter le nombre de chunks pour commencer (par ex. 3)
    for idx, row in df_units.iterrows():
        text = row["text"]
        print(f"\n=== Processing text_unit {idx} (n_tokens={row['n_tokens']}) ===")

        # Option : filtrer les chunks vides / trop courts
        if not isinstance(text, str) or len(text.strip()) < 50:
            print("Skipping (too short)")
            continue

        raw = call_ollama(text)
        entities, relations = parse_output(raw)

        print(f"  -> found {len(entities)} entities, {len(relations)} relations")

        for e in entities:
            key = (e["entity_name"], e["entity_type"])
            # on garde la première description rencontrée
            if key not in all_entities:
                all_entities[key] = e

        all_relations.extend(relations)

        # Pour un premier test, tu peux limiter à quelques chunks
        # if idx >= 2:
        #     break

    # Écriture des CSV
    entities_list = list(all_entities.values())
    entities_csv = CUSTOM_GRAPH_DIR / "entities_qwen3_14b.csv"
    rels_csv = CUSTOM_GRAPH_DIR / "relations_qwen3_14b.csv"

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