from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Configuration centralisée de l'API via variables d'environnement."""
    PROJECT_NAME: str = "Ba7ath Investigation API"
    NEO4J_URI: str
    NEO4J_USER: str
    NEO4J_PASSWORD: str
    API_PREFIX: str = "/api/v1"

    class Config:
        env_file = ".env"

settings = Settings()