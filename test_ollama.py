from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",  # endpoint OpenAI-compatible d'Ollama
    api_key="ollama",                      # valeur bidon acceptée par le proxy
)

resp = client.chat.completions.create(
    model="qwen3:14b",
    messages=[
        {"role": "user", "content": "Résume en une phrase : Zenith vs Tunisie."}
    ],
)

print(resp.choices[0].message.content)