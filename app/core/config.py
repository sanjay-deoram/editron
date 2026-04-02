from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    gemini_api_key: str = ""
    output_dir: Path = Path("output")
    whisper_model_size: str = "base"

    @property
    def pause_removed_dir(self) -> Path:
        return self.output_dir / "pause_removed"

    @property
    def shorts_dir(self) -> Path:
        return self.output_dir / "shorts"


settings = Settings()
