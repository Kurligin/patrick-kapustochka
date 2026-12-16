"""Настройки из переменных окружения и файла .env."""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    llm_base_url: str = "http://127.0.0.1:11434/v1"
    llm_model: str = "qwen3.5-agent:latest"
    llm_api_key: SecretStr = SecretStr("")
    tts_model: str = "elevenlabs/eleven-v4-turbo"  # пусто — только Piper
    data_dir: Path = ROOT / "data"
    voices_dir: Path = ROOT / "voices"
    web_dir: Path = ROOT / "web"
    host: str = "127.0.0.1"
    port: int = 8017
    # открытый показ: без загрузки документов, правки курса по паролю, платные вызовы под лимитом
    demo_mode: bool = False
    demo_author_password: SecretStr = SecretStr("")
    demo_daily_llm_calls: int = 300
    demo_ip_questions: int = 20  # за 10 минут с одного адреса
