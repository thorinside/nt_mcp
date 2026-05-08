"""Configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "", "env_file": ".env", "extra": "ignore"}

    chromadb_path: str = "./data/chromadb"
    gallery_url: str = "https://nt-gallery.nosuch.dev/api/gallery.json"
    clone_dir: str = "/tmp/nt-mcp-repos"
    host: str = "0.0.0.0"
    port: int = 8080
    clone_workers: int = 4
    api_examples_dir: str = ""  # path to distingNT_API examples/ dir (auto-detected if empty)
    allowed_hosts: str = ""  # comma-separated allowed Host headers (e.g. "myapp.fly.dev")


settings = Settings()
