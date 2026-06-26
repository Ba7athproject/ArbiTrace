# Installation et Opérations

Ce document décrit les étapes nécessaires pour configurer l'environnement et exécuter le pipeline d'extraction ainsi que les interfaces utilisateur.

## 📋 Prérequis

- **Python** : 3.13 ou supérieur.
- **Node.js** : 18.x ou supérieur (pour le frontend).
- **Ollama** : Pour l'extraction par LLM (Mistral-Nemo recommandé).
- **Neo4j** : Neo4j Desktop ou instance Docker (APOC requis).
- **Espace disque** : Environ 500 Mo pour les dépendances et le cache.

## 🛠️ Installation

### 1. Environnement Python (Pipeline & Backend)
```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r 04-api-fastapi/requirements.txt
# Installer aussi les dépendances du pipeline si nécessaire
pip install pandas openai markitdown pypdfium2 openpyxl pydantic-settings
```

### 2. Environnement Node (Frontend)
```powershell
cd 05-frontend
npm install
```

### 3. Configuration Ollama
Assurez-vous que le modèle est téléchargé :
```powershell
ollama pull mistral-nemo
```

## 🏃 Exécution du Pipeline de Données

1. **Conversion PDF vers Markdown** :
   Scripts dans `07-markit-extractor/src/`.
2. **Extraction LLM (GraphRAG)** :
   ```powershell
   cd 02-graphrag
   python extract_graph_ollama.py
   ```
3. **Normalisation** :
   ```powershell
   python normalize_for_neo4j.py
   ```
4. **Import Neo4j** :
   Suivre les instructions dans [Normalisation et Import Neo4j](NORMALIZATION_NEO4J.md).

## 🚀 Lancement des Services

### Backend (API FastAPI)
```powershell
cd 04-api-fastapi
uvicorn main:app --reload --port 8000
```
L'API sera disponible sur `http://localhost:8000`. Documentation Swagger sur `/docs`.

### Frontend (Dashboard React)
```powershell
cd 05-frontend
npm run dev
```
Le dashboard sera disponible sur `http://localhost:5173` (ou port indiqué par Vite).

## 🔍 Débogage et Logs

- **Logs API** : Visibles dans la console de lancement d'uvicorn.
- **Logs LLM** : Consultables dans `02-graphrag/logs/`.
- **Cache** : Le pipeline LLM utilise un cache dans `02-graphrag/cache/`.
- **Erreurs fréquentes** :
    - `Neo4j Connection Error` : Vérifiez le fichier `04-api-fastapi/.env`.
    - `CORS Error` : Vérifiez la configuration `allow_origins` dans `04-api-fastapi/main.py`.
