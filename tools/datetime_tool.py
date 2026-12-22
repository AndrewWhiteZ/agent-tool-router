"""Инструмент «Текущие дата и время»."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_core.tools import tool

_WEEKDAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]


@tool
def current_datetime(timezone: str = "UTC") -> str:
    """Возвращает текущие дату и время в указанном часовом поясе (например 'Europe/Moscow' или 'UTC')."""
    try:
        tz = ZoneInfo(timezone)
    except Exception:
        tz = ZoneInfo("UTC")
    now = datetime.now(tz)
    return f"{now.strftime('%Y-%m-%d %H:%M:%S')} ({_WEEKDAYS[now.weekday()]}, {tz.key})"
