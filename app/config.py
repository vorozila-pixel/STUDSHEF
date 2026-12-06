from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str = ""

    app_name: str = "STUDSHEF"
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-lite-latest"

    database_url: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
