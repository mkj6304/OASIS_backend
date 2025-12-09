from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    API_TITLE: str = "CMLRE Marine Metadata Analyzer"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "AI-powered metadata analysis"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_RELOAD: bool = True
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"

settings = Settings()
