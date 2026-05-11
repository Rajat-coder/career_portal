import os

from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    APP_ENV: str = "development"
    OPENAI_API_KEY: str
    GMAIL_CREDENTIALS_PATH: str = "credentials.json"
    GMAIL_TOKEN_PATH: str = "token.json"
    GMAIL_USER_EMAIL: str
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_API_KEY: str = ""
    LANGCHAIN_PROJECT: str = "career_portal"
    LANGSMITH_TRACING: bool = False
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "career_portal"
    LANGSMITH_ENDPOINT: str = "https://api.smith.langchain.com"
    TAVILY_CLIENT_API_KEY: str

    class Config:
        env_file = ".env"

    def apply_runtime_env(self) -> None:
        """
        LangChain/LangSmith tracing reads from process env vars directly.
        Mirror our settings into both the legacy LANGCHAIN_* names and the
        current LANGSMITH_* names so tracing works regardless of SDK path.
        """
        tracing_enabled = self.LANGCHAIN_TRACING_V2 or self.LANGSMITH_TRACING
        api_key = self.LANGSMITH_API_KEY or self.LANGCHAIN_API_KEY
        project = self.LANGSMITH_PROJECT or self.LANGCHAIN_PROJECT

        os.environ["LANGCHAIN_TRACING_V2"] = "true" if tracing_enabled else "false"
        os.environ["LANGSMITH_TRACING"] = "true" if tracing_enabled else "false"

        if api_key:
            os.environ["LANGCHAIN_API_KEY"] = api_key
            os.environ["LANGSMITH_API_KEY"] = api_key

        if project:
            os.environ["LANGCHAIN_PROJECT"] = project
            os.environ["LANGSMITH_PROJECT"] = project

        if self.LANGSMITH_ENDPOINT:
            os.environ["LANGSMITH_ENDPOINT"] = self.LANGSMITH_ENDPOINT

settings = Settings()
