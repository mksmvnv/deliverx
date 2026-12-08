from pathlib import Path

from pydantic import BaseModel, HttpUrl, SecretStr

from src.utils.loaders import yaml_loader


class BotSettings(BaseModel):
    """Bot settings."""

    token: SecretStr
    admin_ids: list[int]
    private_group_ids: list[int]
    welcome_photo_path: Path = Path("static/welcome.png")
    menu_url: HttpUrl


class GoogleSettings(BaseModel):
    """Google settings."""

    sheet_url: str
    credentials_path: Path


class LoggerSettings(BaseModel):
    """Logger settings."""

    level: str
    format: str
    path: Path


class Settings(BaseModel):
    """Main settings."""

    bot: BotSettings
    google: GoogleSettings
    logger: LoggerSettings


def get_settings() -> Settings:
    """Get settings from yaml file."""
    settings_path = Path(__file__).resolve().parents[2] / ".config" / "settings.yaml"
    settings_data = yaml_loader(settings_path)
    return Settings(**settings_data)


settings = get_settings()
