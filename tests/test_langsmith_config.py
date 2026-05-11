import os

from app.core.config import Settings


def test_apply_runtime_env_sets_langsmith_and_legacy_vars(monkeypatch):
    for key in [
        "LANGCHAIN_TRACING_V2",
        "LANGCHAIN_API_KEY",
        "LANGCHAIN_PROJECT",
        "LANGSMITH_TRACING",
        "LANGSMITH_API_KEY",
        "LANGSMITH_PROJECT",
        "LANGSMITH_ENDPOINT",
    ]:
        monkeypatch.delenv(key, raising=False)

    cfg = Settings(
        DATABASE_URL="sqlite:///tmp.db",
        OPENAI_API_KEY="test-openai",
        GMAIL_USER_EMAIL="test@example.com",
        TAVILY_CLIENT_API_KEY="test-tavily",
        LANGCHAIN_TRACING_V2=True,
        LANGCHAIN_API_KEY="legacy-key",
        LANGCHAIN_PROJECT="career_portal",
    )

    cfg.apply_runtime_env()

    assert os.environ["LANGCHAIN_TRACING_V2"] == "true"
    assert os.environ["LANGSMITH_TRACING"] == "true"
    assert os.environ["LANGCHAIN_API_KEY"] == "legacy-key"
    assert os.environ["LANGSMITH_API_KEY"] == "legacy-key"
    assert os.environ["LANGCHAIN_PROJECT"] == "career_portal"
    assert os.environ["LANGSMITH_PROJECT"] == "career_portal"
    assert os.environ["LANGSMITH_ENDPOINT"] == "https://api.smith.langchain.com"
