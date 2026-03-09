"""Configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "", "env_file": ".env"}

    openai_api_key: str = ""
    chromadb_path: str = "./data/chromadb"
    gallery_url: str = "https://nt-gallery.nosuch.dev/api/gallery.json"
    clone_dir: str = "/tmp/nt-mcp-repos"
    host: str = "0.0.0.0"
    port: int = 8080
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    clone_workers: int = 4
    embedding_batch_size: int = 100


settings = Settings()
