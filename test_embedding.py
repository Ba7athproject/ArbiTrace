from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

resp = client.embeddings.create(
    model="nomic-embed-text:latest",
    input=[
        "Zenith Energy est en litige avec la Tunisie au sujet de concessions pétrolières.",
        "L'ETAP est la compagnie nationale tunisienne d'activités pétrolières.",
    ],
)

print("Nombre d'embeddings:", len(resp.data))
print("Taille du premier vecteur:", len(resp.data[0].embedding))