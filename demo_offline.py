"""Офлайн-демо: тот же конвейер агента (выбор тула -> логирование -> память), но с заглушкой LLM.

Позволяет проверить архитектуру без API-ключей DeepSeek: заглушка маршрутизирует
запрос к нужному инструменту по ключевым словам.
"""
from __future__ import annotations

import re

import settings
from agent import ConversationalAgent, build_agent
from callbacks import build_callbacks
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from logging_setup import setup_logging
from memory import SQLAlchemyChatMessageHistory, make_get_session_history
from tools import get_tools


class MockToolRouterLLM(BaseChatModel):
    """Заглушка LLM: маршрутизирует запрос к инструменту по ключевым словам."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._bound_tools = []

    def bind_tools(self, tools, **kwargs):
        self._bound_tools = list(tools)
        return self

    @property
    def _llm_type(self) -> str:
        return "mock-tool-router"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        last = messages[-1]
        if getattr(last, "type", "") == "tool":
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content=f"Готово. {last.content}"))]
            )

        text = last.content if isinstance(last.content, str) else str(last.content)
        decision = self._route(text)
        if decision is None:
            return ChatResult(
                generations=[
                    ChatGeneration(
                        message=AIMessage(
                            content="(офлайн) Не понял запрос. Примеры: 'посчитай 2+2', "
                            "'погода в Москве', 'расскажи про Python', 'который час'."
                        )
                    )
                ]
            )

        name, args = decision
        message = AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "mock-1"}])
        return ChatResult(generations=[ChatGeneration(message=message)])

    def _route(self, text: str):
        low = text.lower()

        if re.search(r"погод|weather", low):
            match = re.search(r"погод\w*\s+в\s+([А-ЯЁA-Za-z][\w\-]*)", text, re.I)
            city = match.group(1) if match else "Москва"
            return ("get_weather", {"city": city})

        if re.search(r"посчита|вычисли|calculate|сколько будет|\d\s*[\+\-\*/]", low):
            match = re.search(r"([0-9][0-9\s+\-*/().]*[0-9)])", text)
            expression = match.group(1).strip() if match else "2+2"
            return ("calculator", {"expression": expression})

        if re.search(r"википед|кто такой|что такое|расскажи|wikipedia|кто ", low):
            query = re.sub(
                r"(?i)\b(расскажи|что такое|кто такой|кто|про|об|о|википед\w*|wikipedia|мне|пожалуйста)\b",
                " ",
                text,
            )
            query = re.sub(r"\s+", " ", query).strip(" ?.!,")
            return ("wikipedia_search", {"query": query or text})

        if re.search(r"который|время|дата|какой сегодня|time|date|сегодня|сейчас", low):
            return ("current_datetime", {"timezone": "Asia/Yekaterinburg"})

        return None


def main() -> None:
    logger = setup_logging(settings.LOG_DIR, settings.LOG_LEVEL)
    logger.info("=== Офлайн-демо агента (mock LLM) ===")

    tools = get_tools()
    graph = build_agent(MockToolRouterLLM(), tools)
    callbacks = build_callbacks(logger, None)
    agent = ConversationalAgent(graph, make_get_session_history(settings.DATABASE_URL))

    session_id = "offline-demo"
    queries = [
        "посчитай 12 * 8 + 2",
        "какая погода в Сочи?",
        "расскажи про Python",
        "который сейчас час?",
    ]

    print("\n=== Демонстрация: выбор инструментов, логирование, память ===\n")
    for query in queries:
        print(f">>> Вы: {query}")
        answer = agent.run(query, session_id, callbacks)
        print(f"<<< Агент: {answer}\n")

    history = SQLAlchemyChatMessageHistory(
        session_id=session_id, connection_string=settings.DATABASE_URL
    )
    stored = history.messages
    print("\n=== Сохранённая в БД история диалога (память) ===")
    for msg in stored:
        role = "Вы" if msg.type == "human" else "Агент"
        print(f"[{role}] {msg.content}")
    print(f"\nВсего сообщений в памяти: {len(stored)}. Лог записан в logs/agent.log.")


if __name__ == "__main__":
    main()
