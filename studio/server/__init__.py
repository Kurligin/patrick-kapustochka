"""Load local configuration before any module initializes its storage or model selection."""

from dotenv import load_dotenv

load_dotenv(".env")
