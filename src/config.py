from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./data/tracker.db"
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    log_level: str = "INFO"
    discover_interval_minutes: int = 60
    snapshot_interval_minutes: int = 15
    max_tracking_hours: int = 72
    spike_multiplier: float = 3.0
    reversal_pct_off_peak: float = 0.4
    iv_compression_pct: float = 0.25
    port: int = 8080

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
