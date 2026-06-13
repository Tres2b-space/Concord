"""
Concord Configuration
"""
from pydantic_settings import BaseSettings
from typing import Dict, Optional
import os


class AgentModelConfig(BaseSettings):
    """Per-agent model configuration"""
    provider: str = "nvidia"
    model: str
    temperature: float = 0.7
    max_tokens: Optional[int] = None


class ConcordConfig(BaseSettings):
    """Main application configuration"""
    
    # API Keys
    NVIDIA_API_KEY: str = ""
    
    # Environment
    CONCORD_ENV: str = "development"
    CONCORD_LOG_LEVEL: str = "INFO"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Model Configuration - FASTEST model for all agents (same model, demo purposes)
    # UI shows different model names for each agent role
    MODEL_NAME: str = "meta/llama-3.1-70b-instruct"  # 70B - Fast and high quality for demos!
    
    PLANNER_MODEL: AgentModelConfig = AgentModelConfig(
        provider="nvidia",
        model=MODEL_NAME,
        temperature=0.3
    )
    
    REASONING_MODEL: AgentModelConfig = AgentModelConfig(
        provider="nvidia",
        model=MODEL_NAME,
        temperature=0.2
    )
    
    CODING_MODEL: AgentModelConfig = AgentModelConfig(
        provider="nvidia",
        model=MODEL_NAME,
        temperature=0.1
    )
    
    EXPLAINER_MODEL: AgentModelConfig = AgentModelConfig(
        provider="nvidia",
        model=MODEL_NAME,
        temperature=0.5
    )
    
    # Performance
    MAX_CONCURRENT_AGENTS: int = 4
    REQUEST_TIMEOUT: int = 120
    CONNECTION_POOL_SIZE: int = 10
    ENABLE_STREAMING: bool = True
    ENABLE_CACHING: bool = True
    CACHE_TTL_SECONDS: int = 300
    
    # Memory
    MAX_CONTEXT_LENGTH: int = 4096
    COMPRESSION_THRESHOLD: int = 3000
    SESSION_MEMORY_ENABLED: bool = True
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = ConcordConfig()


def get_model_config(agent_type: str) -> AgentModelConfig:
    """Get model configuration for a specific agent"""
    mapping = {
        "planner": settings.PLANNER_MODEL,
        "reasoning": settings.REASONING_MODEL,
        "coding": settings.CODING_MODEL,
        "explainer": settings.EXPLAINER_MODEL,
    }
    return mapping.get(agent_type, settings.PLANNER_MODEL)