"""Централизованные настройки приложения (читаются из переменных окружения и .env)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# --- DeepSeek (OpenAI-совместимый провайдер) ---
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

# --- Память диалога (SQLAlchemy: SQLite по умолчанию, Postgres опционально) ---
_default_db = (BASE_DIR / "data" / "chat_history.db").as_posix()
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_default_db}")

# --- Langfuse трейсинг ---
LANGFUSE_ENABLED = os.getenv("LANGFUSE_ENABLED", "1").lower() in ("1", "true", "yes")
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "")  # пусто => облако Langfuse

# --- Логирование ---
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_DIR = BASE_DIR / "logs"

DEFAULT_SESSION_ID = os.getenv("DEFAULT_SESSION_ID", "demo-session")
