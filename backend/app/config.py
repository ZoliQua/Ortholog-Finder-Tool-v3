from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Ortholog Finder Tool"
    app_version: str = "2.0.0"
    debug: bool = False

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/ortholog.db"

    # API cache TTL defaults (seconds)
    cache_ttl_short: int = 7 * 24 * 3600  # 7 days
    cache_ttl_medium: int = 14 * 24 * 3600  # 14 days
    cache_ttl_long: int = 30 * 24 * 3600  # 30 days

    # External API base URLs
    oma_api_url: str = "https://omabrowser.org/api"
    orthodb_api_url: str = "https://data.orthodb.org/v11"
    string_api_url: str = "https://string-db.org/api"
    uniprot_api_url: str = "https://rest.uniprot.org"
    reactome_api_url: str = "https://reactome.org/ContentService"
    quickgo_api_url: str = "https://www.ebi.ac.uk/QuickGO/services"

    # Rate limits (requests per second)
    api_rate_limit: float = 5.0

    model_config = {"env_prefix": "OFT_", "env_file": ".env"}


settings = Settings()
