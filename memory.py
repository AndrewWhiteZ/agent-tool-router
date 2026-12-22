"""Память диалога на SQLAlchemy: одинаково работает с SQLite и Postgres (DATABASE_URL)."""
from __future__ import annotations

import logging
from pathlib import Path

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine, func
from sqlalchemy.orm import declarative_base, sessionmaker

logger = logging.getLogger("agent.memory")

Base = declarative_base()


class MessageRow(Base):
    """Строка таблицы истории сообщений."""

    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(255), index=True, nullable=False)
    role = Column(String(50), nullable=False)  # human | ai
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class SQLAlchemyChatMessageHistory(BaseChatMessageHistory):
    """История сообщений диалога, хранимая в SQLite или Postgres через SQLAlchemy."""

    def __init__(self, session_id: str, connection_string: str) -> None:
        self.session_id = session_id
        self.connection_string = connection_string

        if connection_string.startswith("sqlite:///"):
            db_path = connection_string[len("sqlite:///"):]
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(connection_string, future=True)
        self._session_factory = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)
        logger.debug(
            "История инициализирована: session_id=%s, db=%s", session_id, connection_string
        )

    def add_message(self, message: BaseMessage) -> None:
        """Сохраняет одно сообщение (только реплики human/ai, служебные не пишем)."""
        if message.type not in ("human", "ai"):
            return
        with self._session_factory() as session:
            session.add(
                MessageRow(
                    session_id=self.session_id, role=message.type, content=str(message.content)
                )
            )
            session.commit()

    def add_messages(self, messages: list[BaseMessage]) -> None:
        for message in messages:
            self.add_message(message)

    def clear(self) -> None:
        with self._session_factory() as session:
            session.query(MessageRow).filter(MessageRow.session_id == self.session_id).delete()
            session.commit()

    @property
    def messages(self) -> list[BaseMessage]:
        with self._session_factory() as session:
            rows = (
                session.query(MessageRow)
                .filter(MessageRow.session_id == self.session_id)
                .order_by(MessageRow.id)
                .all()
            )
        result: list[BaseMessage] = []
        for row in rows:
            if row.role == "human":
                result.append(HumanMessage(content=row.content))
            elif row.role == "ai":
                result.append(AIMessage(content=row.content))
            elif row.role == "system":
                result.append(SystemMessage(content=row.content))
        return result


def make_get_session_history(connection_string: str):
    """Фабрика истории: get_session_history(session_id) -> история для этой сессии."""

    def get_session_history(session_id: str) -> SQLAlchemyChatMessageHistory:
        return SQLAlchemyChatMessageHistory(
            session_id=session_id, connection_string=connection_string
        )

    return get_session_history
