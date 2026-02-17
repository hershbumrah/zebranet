"""Agent configuration settings."""

from functools import lru_cache
from pydantic_settings import BaseSettings


class AgentConfig(BaseSettings):
    """Agent configuration from environment variables."""

    llm_provider: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    
    # Agent behavior (optional with defaults)
    temperature: float = 0.7
    max_tokens: int = 2048
    top_p: float = 0.95
    
    # Timeouts (seconds)
    request_timeout: int = 60
    
    class Config:
        env_prefix = "LLM_"
        case_sensitive = False


@lru_cache()
def get_agent_config() -> AgentConfig:
    """Get cached agent configuration."""
    from app.config import get_settings
    
    settings = get_settings()
    return AgentConfig(
        llm_provider=settings.LLM_PROVIDER,
        llm_base_url=settings.LLM_BASE_URL,
        llm_api_key=settings.LLM_API_KEY,
        llm_model=settings.LLM_MODEL,
    )
