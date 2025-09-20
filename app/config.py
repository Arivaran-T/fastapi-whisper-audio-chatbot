from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "FastAPI RAG Chatbot with JSON"
    HOST: str = "localhost"
    PORT: int = 8000
    RELOAD: bool = True
    API_PREFIX: str = "/api/v1"
    OPENAI_API_KEY: str

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
