from pathlib import Path

from graphrag.query import QueryEngine

BASE_DIR = Path(r"D:\gr_enquetes\02-graphrag")
OUTPUT_DIR = BASE_DIR / "output"


def main():
    # Charge l'index GraphRAG existant
    engine = QueryEngine.from_dir(str(OUTPUT_DIR))

    # Exemple de question "global"
    query = (
        "Summarize the ICSID arbitration case between Zenith Energy Africa Ltd., "
        "Zenith Overseas Assets Ltd., Compagnie du Désert Ltd. and the Republic of "
        "Tunisia (ICSID Case No. ARB/23/18): parties, subject of dispute, tribunal, "
        "procedural timeline up to April 29, 2026."
    )

    print("=== GLOBAL SEARCH ===")
    result_global = engine.global_search(query)
    print("\n[GLOBAL ANSWER]\n")
    print(result_global.response)

    # Exemple de question "local" centrée sur une entité clé
    query_local = "What entities and relationships are most relevant to ICSID Case ARB/23/18?"
    print("\n=== LOCAL SEARCH ===")
    result_local = engine.local_search(query_local)
    print("\n[LOCAL ANSWER]\n")
    print(result_local.response)


if __name__ == "__main__":
    main()