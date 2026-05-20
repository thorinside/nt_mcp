"""Configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "", "env_file": ".env"}

    openai_api_key: str = ""
    openai_base_url: str = ""  # e.g. "http://dev.local:1234/v1" for LM Studio
    chromadb_path: str = "./data/chromadb"
    gallery_url: str = "https://nt-gallery.nosuch.dev/api/gallery.json"
    clone_dir: str = "/tmp/nt-mcp-repos"
    host: str = "0.0.0.0"
    port: int = 8080
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    clone_workers: int = 4
    embedding_batch_size: int = 100
    api_examples_dir: str = ""  # path to distingNT_API examples/ dir (auto-detected if empty)


settings = Settings()
