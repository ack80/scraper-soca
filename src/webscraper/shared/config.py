
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"extra": "ignore", "env_file": ".env"}

    app_name: str = "webscraper"
    debug: bool = True

    db_type: str = "sqlite"
    db_url: str = "sqlite:///data/webscraper.db"

    supabase_url: str | None = None
    supabase_key: str | None = None

    playwright_headless: bool = False
    browser_pool_size: int = 2

    notifier_type: str = "email"
    smtp_host: str = "localhost"
    smtp_port: int = 25
    smtp_user: str | None = None
    smtp_password: str | None = None

    sri_ano: str | None = None
    sri_mes: str | None = None
    sri_dia: str | None = None
    sri_tipo: str | None = None
    sri_output_dir: str = "output/sri"

    @property
    def profile_dir(self) -> str:
        import os
        return os.environ.get("WS_PROFILE_DIR", os.path.expanduser("~/.webscraper-profiles"))


settings = Settings()
