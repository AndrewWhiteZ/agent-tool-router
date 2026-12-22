"""Инструмент «Поиск по Википедии» через MediaWiki API."""
from __future__ import annotations

import re

import httpx

from langchain_core.tools import tool

_API = "https://ru.wikipedia.org/w/api.php"
_HEADERS = {"User-Agent": "AgentToolRouter/1.0 (educational project; langchain agent demo)"}
_TAG_RE = re.compile(r"<[^>]+>")


def _clean(snippet: str) -> str:
    return _TAG_RE.sub("", snippet)


@tool
def wikipedia_search(query: str) -> str:
    """Ищет информацию в Википедии и возвращает заголовки статей с краткими описаниями. Используй для фактических вопросов."""
    try:
        with httpx.Client(timeout=20, headers=_HEADERS) as client:
            resp = client.get(
                _API,
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "format": "json",
                    "srlimit": 3,
                    "srprop": "snippet",
                },
            )
            resp.raise_for_status()
            results = resp.json().get("query", {}).get("search", [])
    except Exception as exc:  # noqa: BLE001
        return f"Не удалось выполнить поиск '{query}': {exc}"

    if not results:
        return f"По запросу '{query}' ничего не найдено в Википедии."

    lines = [f"Результаты Википедии по запросу '{query}':"]
    for item in results:
        lines.append(f"- {item['title']}: {_clean(item.get('snippet', ''))}")
    return "\n".join(lines)
