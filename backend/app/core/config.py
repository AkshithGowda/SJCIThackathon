from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SHADOWGRID_", env_file=".env", extra="ignore")

    app_name: str = "ShadowGrid"
    debug: bool = False

    backend_root: Path = Path(__file__).resolve().parents[2]
    # Override with SHADOWGRID_DATABASE_URL if needed
    database_url: str | None = None

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    sim_tick_hz: float = 10.0
    blackbox_snapshot_interval_s: float = 0.5
    flight_path_max_points: int = 500


settings = Settings()
