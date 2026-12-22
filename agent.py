"""Сборка агента: LLM + инструменты + память (диалог)."""
from __future__ import annotations

import logging

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage

logger = logging.getLogger("agent")

SYSTEM_PROMPT = (
    "Ты — полезный ассистент с доступом к инструментам. "
    "Определи по запросу пользователя, какой инструмент нужен, и вызови его. "
    "Доступные инструменты:\n"
    "- calculator — математические вычисления;\n"
    "- get_weather — текущая погода в городе;\n"
    "- wikipedia_search — фактическая информация и справка;\n"
    "- current_datetime — текущие дата и время.\n"
    "Если вопрос не требует инструмента, отвечай напрямую. Отвечай на русском языке."
)


def build_llm(api_key: str, model: str, base_url: str):
    """Создаёт ChatOpenAI, указывающий на DeepSeek (OpenAI-совместимый API)."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=0,
        timeout=60,
        max_retries=2,
    )


def build_agent(llm, tools):
    """Собирает tool-calling агент (LangGraph) через create_agent.

    Агент сам выбирает инструмент по запросу и вызывает его в цикле,
    пока не сформирует итоговый ответ.
    """
    return create_agent(llm, tools, system_prompt=SYSTEM_PROMPT)


class ConversationalAgent:
    """Агент с памятью диалога: подгружает историю сессии из БД и сохраняет новые реплики."""

    def __init__(self, graph, get_session_history) -> None:
        self.graph = graph
        self.get_session_history = get_session_history

    def run(self, question: str, session_id: str, callbacks=None) -> str:
        history = self.get_session_history(session_id)
        messages = list(history.messages) + [HumanMessage(content=question)]

        config = {"callbacks": callbacks} if callbacks else {}
        result = self.graph.invoke({"messages": messages}, config=config)

        answer = ""
        for m in reversed(result.get("messages", [])):
            if m.type == "ai" and m.content:
                answer = m.content if isinstance(m.content, str) else str(m.content)
                break

        history.add_messages([HumanMessage(content=question), AIMessage(content=answer)])
        return answer
