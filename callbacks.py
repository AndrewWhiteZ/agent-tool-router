"""Callback-обработчики LangChain: логирование выбора инструментов агентом."""
from __future__ import annotations

import logging

from langchain_core.callbacks import BaseCallbackHandler


class ToolSelectionCallbackHandler(BaseCallbackHandler):
    """Пишет в лог, какой инструмент выбрал агент, с какими аргументами и что вернул."""

    def __init__(self, logger: logging.Logger | None = None) -> None:
        self.logger = logger or logging.getLogger("agent.tools")
        self._counter = 0

    def on_tool_start(self, serialized, input_str, **kwargs) -> None:
        name = serialized.get("name", "unknown")
        self._counter += 1
        self.logger.info(
            "🔧 ВЫБРАН ИНСТРУМЕНТ #%d: %s | аргументы: %s", self._counter, name, input_str
        )

    def on_tool_end(self, output, **kwargs) -> None:
        text = getattr(output, "content", output)
        self.logger.info("РЕЗУЛЬТАТ: %s", str(text)[:400])

    def on_tool_error(self, error, **kwargs) -> None:
        self.logger.error("ОШИБКА: %s", error)


def build_callbacks(logger: logging.Logger | None = None, langfuse_handler=None) -> list:
    """Собирает список callbacks: логирование выбора тулов + (опционально) Langfuse."""
    callbacks: list = [ToolSelectionCallbackHandler(logger)]
    if langfuse_handler is not None:
        callbacks.append(langfuse_handler)
    return callbacks
