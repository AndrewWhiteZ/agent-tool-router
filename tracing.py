"""Интеграция с Langfuse для трейсинга запусков агента."""
from __future__ import annotations

import logging
import os

logger = logging.getLogger("agent.tracing")


def build_langfuse_handler(public_key: str, secret_key: str, host: str, enabled: bool = True):
    """Возвращает CallbackHandler Langfuse либо None, если трейсинг не настроен."""
    if not enabled:
        logger.info("Трейсинг Langfuse отключён (LANGFUSE_ENABLED=0).")
        return None
    if not (public_key and secret_key):
        logger.warning(
            "Langfuse не подключён: не заданы LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY."
        )
        return None

    os.environ["LANGFUSE_PUBLIC_KEY"] = public_key
    os.environ["LANGFUSE_SECRET_KEY"] = secret_key
    if host:
        os.environ["LANGFUSE_BASE_URL"] = host
        os.environ["LANGFUSE_HOST"] = host

    try:
        from langfuse.langchain import CallbackHandler  # langfuse >= 3
    except ImportError:
        from langfuse.callback import CallbackHandler  # langfuse 2.x (совместимость)

    handler = CallbackHandler()
    logger.info("✅ Трейсинг Langfuse включён: host=%s", host or "cloud.langfuse.com")
    return handler
