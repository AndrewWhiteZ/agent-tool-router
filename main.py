"""Точка входа: интерактивный агент на DeepSeek с логированием, памятью и трейсингом Langfuse."""
from __future__ import annotations

import uuid

import settings
from agent import ConversationalAgent, build_agent, build_llm
from callbacks import build_callbacks
from logging_setup import setup_logging
from memory import make_get_session_history
from tools import get_tools
from tracing import build_langfuse_handler


def main() -> None:
    logger = setup_logging(settings.LOG_DIR, settings.LOG_LEVEL)
    logger.info("=== Запуск агента (DeepSeek) ===")

    if not settings.DEEPSEEK_API_KEY:
        logger.error(
            "DEEPSEEK_API_KEY не задан. Заполните .env или запустите demo_offline.py для офлайн-демо."
        )
        raise SystemExit(1)

    tools = get_tools()
    logger.info("Загружено инструментов: %s", [t.name for t in tools])

    llm = build_llm(settings.DEEPSEEK_API_KEY, settings.DEEPSEEK_MODEL, settings.DEEPSEEK_BASE_URL)
    graph = build_agent(llm, tools)

    langfuse_handler = build_langfuse_handler(
        settings.LANGFUSE_PUBLIC_KEY,
        settings.LANGFUSE_SECRET_KEY,
        settings.LANGFUSE_HOST,
        settings.LANGFUSE_ENABLED,
    )
    callbacks = build_callbacks(logger, langfuse_handler)

    agent = ConversationalAgent(graph, make_get_session_history(settings.DATABASE_URL))

    session_id = settings.DEFAULT_SESSION_ID
    print("\nАгент готов. Введите вопрос (команды: /new — новая сессия, /exit — выход).\n")
    print(f"session_id = {session_id}\n")

    while True:
        try:
            user_input = input("Вы: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue
        if user_input.lower() in ("/exit", "/quit", "выход"):
            break
        if user_input.lower() in ("/new", "новая"):
            session_id = f"session-{uuid.uuid4().hex[:8]}"
            print(f"Новая сессия: {session_id}\n")
            continue

        try:
            answer = agent.run(user_input, session_id, callbacks)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Ошибка при обработке запроса")
            answer = f"Ошибка: {exc}"

        print(f"\nАгент: {answer}\n")


if __name__ == "__main__":
    main()
