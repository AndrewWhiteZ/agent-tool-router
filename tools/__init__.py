"""Набор инструментов агента."""
from .calculator import calculator
from .datetime_tool import current_datetime
from .weather import get_weather
from .wikipedia_search import wikipedia_search

ALL_TOOLS = [calculator, get_weather, wikipedia_search, current_datetime]


def get_tools():
    """Возвращает список доступных инструментов (>= 3, как требуется)."""
    return list(ALL_TOOLS)
