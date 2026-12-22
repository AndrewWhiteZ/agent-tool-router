"""Инструмент «Погода» через бесплатный Open-Meteo API (без ключа)."""
from __future__ import annotations

import httpx

from langchain_core.tools import tool

_GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

_WMO = {
    0: "ясно",
    1: "преимущественно ясно",
    2: "переменная облачность",
    3: "пасмурно",
    45: "туман",
    48: "изморозь",
    51: "лёгкая морось",
    53: "морось",
    55: "сильная морось",
    61: "небольшой дождь",
    63: "дождь",
    65: "сильный дождь",
    71: "небольшой снег",
    73: "снег",
    75: "сильный снег",
    77: "снежная крупа",
    80: "ливень",
    81: "сильный ливень",
    82: "очень сильный ливень",
    85: "снегопад",
    86: "сильный снегопад",
    95: "гроза",
    96: "гроза с градом",
    99: "сильная гроза с градом",
}


@tool
def get_weather(city: str) -> str:
    """Возвращает текущую погоду в городе (температура, ощущается как, влажность, ветер). Например: get_weather('Москва')."""
    try:
        with httpx.Client(timeout=20) as client:
            geo_resp = client.get(
                _GEO_URL,
                params={"name": city, "count": 1, "language": "ru", "format": "json"},
            )
            geo_resp.raise_for_status()
            places = geo_resp.json().get("results") or []
            if not places:
                return f"Город '{city}' не найден."

            place = places[0]
            name = place.get("name", city)
            country = place.get("country", "")

            forecast_resp = client.get(
                _FORECAST_URL,
                params={
                    "latitude": place["latitude"],
                    "longitude": place["longitude"],
                    "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
                },
            )
            forecast_resp.raise_for_status()
            current = forecast_resp.json()["current"]

        return (
            f"Погода в {name} ({country}): {current['temperature_2m']} °C, "
            f"ощущается как {current['apparent_temperature']} °C, "
            f"{_WMO.get(current['weather_code'], 'неизвестно')}; "
            f"влажность {current['relative_humidity_2m']}%, ветер {current['wind_speed_10m']} км/ч."
        )
    except Exception as exc:  # noqa: BLE001
        return f"Не удалось получить погоду для '{city}': {exc}"
