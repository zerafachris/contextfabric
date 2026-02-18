"""Application settings using Pydantic."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/contextfabric"
    database_echo: bool = False

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_ttl: int = 3600  # 1 hour default TTL

    # Authentication
    api_key_secret: Optional[str] = None
    oidc_issuer_url: Optional[str] = None
    oidc_client_id: Optional[str] = None
    oidc_client_secret: Optional[str] = None

    # VCS Integration
    github_token: Optional[str] = None
    gitlab_token: Optional[str] = None

    # MCP Server
    mcp_server_host: str = "0.0.0.0"
    mcp_server_port: int = 8000

    # API Server
    api_host: str = "0.0.0.0"
    api_port: int = 8001

    # Dashboard
    dashboard_host: str = "0.0.0.0"
    dashboard_port: int = 7860

    # Security
    enable_firewall: bool = False  # Phase 3 feature
    require_approval_for_high_risk: bool = False  # Phase 3 feature


settings = Settings()

