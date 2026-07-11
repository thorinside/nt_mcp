"""Configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Ignore retired embedding settings that may remain in an operator's
    # environment during a rolling upgrade.
    model_config = {"env_prefix": "", "env_file": ".env", "extra": "ignore"}

    search_db_path: str = "./data/search.db"
    gallery_url: str = "https://nt-gallery.nosuch.dev/api/gallery.json"
    clone_dir: str = "/tmp/nt-mcp-repos"
    host: str = "0.0.0.0"
    port: int = 8080
    clone_workers: int = 4
    api_examples_dir: str = (
        ""  # path to distingNT_API examples/ dir (auto-detected if empty)
    )


settings = Settings()
