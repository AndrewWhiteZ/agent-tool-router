# Агент с выбором инструментов (LangChain + DeepSeek + Langfuse)

<img width="1040" height="499" alt="image" src="https://github.com/user-attachments/assets/8609d6a6-f91c-487f-85aa-966dcd80f093" />

<img width="2558" height="1345" alt="image" src="https://github.com/user-attachments/assets/db40d22a-87dd-45cc-826d-7e69c52b1fe9" />

Учебный проект: агент, который **сам выбирает нужный инструмент (tool)** в зависимости от
запроса пользователя. Реализовано **4 инструмента**, **логирование выбора инструмента**,
**память диалога** (SQLite/Postgres через SQLAlchemy) и **трейсинг Langfuse**.

## Что реализовано (соответствие заданию)

| Требование | Реализация |
|---|---|
| Агент переключается на нужный tool (≥ 3 тулов) | 4 инструмента, `create_agent` (LangChain/LangGraph) |
| Логирование выбранного инструмента | `ToolSelectionCallbackHandler` + файл `logs/agent.log` |
| Память диалога (Postgres) | `SQLAlchemyChatMessageHistory` (SQLite по умолчанию, Postgres по `DATABASE_URL`) |
| Трейсинг Langfuse | `CallbackHandler` из `langfuse.langchain` |

## Инструменты (4 шт.)

1. **`calculator`** — безопасное вычисление математических выражений (через `ast`, без `eval`).
2. **`get_weather`** — текущая погода в городе (бесплатный Open-Meteo API, без ключа).
3. **`wikipedia_search`** — поиск по Википедии (MediaWiki API).
4. **`current_datetime`** — текущие дата и время в часовом поясе.

## Структура проекта

```
agent-tool-router/
├── settings.py              # конфигурация из .env
├── logging_setup.py         # логирование (консоль + logs/agent.log)
├── callbacks.py             # CallbackHandler: логирует выбранный инструмент
├── memory.py                # память диалога (SQLAlchemy: SQLite / Postgres)
├── tracing.py               # интеграция Langfuse
├── agent.py                 # сборка агента (create_agent + память)
├── tools/                   # инструменты
│   ├── calculator.py
│   ├── weather.py
│   ├── wikipedia_search.py
│   └── datetime_tool.py
├── main.py                  # интерактивный запуск (DeepSeek)
├── demo_offline.py          # офлайн-демо без API-ключей (mock LLM)
├── docker-compose.langfuse.yml  # self-hosted Langfuse (Docker)
└── requirements.txt
```

## Установка

```powershell
cd agent-tool-router
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Скопируйте `.env.example` в `.env` и заполните ключи:


### Переменные окружения (.env)

| Переменная | Назначение |
|---|---|
| `DEEPSEEK_API_KEY` | ключ DeepSeek API (для реального запуска) |
| `DEEPSEEK_MODEL` | модель (`deepseek-chat`) |
| `DATABASE_URL` | `sqlite:///data/chat_history.db` или `postgresql+psycopg://...` |
| `LANGFUSE_PUBLIC_KEY` | public key Langfuse (`pk-lf-...`) |
| `LANGFUSE_SECRET_KEY` | secret key Langfuse (`sk-lf-...`) |
| `LANGFUSE_HOST` | self-hosted `http://localhost:3000` или облако `https://cloud.langfuse.com` |

## Запуск

### Офлайн-демо (без ключей, mock LLM)

```powershell
python demo_offline.py
```

Заглушка LLM маршрутизирует запрос к инструменту по ключевым словам — полностью повторяет
конвейер агента (выбор тула → логирование → память). Подходит для проверки без API-ключей.

### Реальный агент (DeepSeek)

```powershell
python main.py
```

Агент сам выбирает инструмент через LLM. Команды: `/new` — новая сессия, `/exit` — выход.

## Логирование выбора инструмента

Ключевой класс — `ToolSelectionCallbackHandler` (`callbacks.py`). Он перехватывает
`on_tool_start`/`on_tool_end` и пишет в лог, **какой инструмент выбрал агент и с какими
аргументами**. Лог дублируется в файл `logs/agent.log`:

```
16:07:07 | INFO | agent | ВЫБРАН ИНСТРУМЕНТ #1: calculator | аргументы: {'expression': '12 * 8 + 2'}
16:07:07 | INFO | agent | РЕЗУЛЬТАТ ИНСТРУМЕНТА: 12 * 8 + 2 = 98
16:07:10 | INFO | agent | ВЫБРАН ИНСТРУМЕНТ #2: get_weather | аргументы: {'city': 'Сочи'}
16:07:10 | INFO | agent | РЕЗУЛЬТАТ ИНСТРУМЕНТА: Погода в Сочи (Россия): 14.8 °C, ...
```

## Память диалога

`memory.py` реализует историю через SQLAlchemy, поэтому БД меняется только строкой подключения:

- **SQLite** (по умолчанию, работает из коробки):
  `DATABASE_URL=sqlite:///data/chat_history.db`
- **Postgres** (нужен сервер + `pip install psycopg[binary]`):
  `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/agent_memory`

Каждая сессия (`session_id`) хранит свою историю отдельно; агент подгружает её перед ответом
и дописывает новые реплики.

## Трейсинг Langfuse

Трейсинг подключается через `CallbackHandler` и передаётся в `config={"callbacks": [...]}`.
В дашборде Langfuse видны трассы: цепочка агента → LLM → выбранный инструмент → результат.

### Self-hosted Langfuse (локально, Docker)

```powershell
docker compose -f docker-compose.langfuse.yml up -d
```

Затем откройте http://localhost:3000, создайте пользователя и проект, возьмите
`pk-lf-...` / `sk-lf-...` и положите их в `.env` с `LANGFUSE_HOST=http://localhost:3000`.

### Облако Langfuse

Создайте проект на https://cloud.langfuse.com, скопируйте ключи в `.env` и укажите
`LANGFUSE_HOST=https://cloud.langfuse.com`.

---

## Пример вывода (офлайн-демо)

```
=== Демонстрация: выбор инструментов, логирование, память ===

>>> Вы: посчитай 12 * 8 + 2
<<< Агент: Готово. 12 * 8 + 2 = 98

>>> Вы: какая погода в Сочи?
<<< Агент: Готово. Погода в Сочи (Россия): 14.8 °C, ощущается как 13.6 °C, ясно; влажность 58%, ветер 2.5 км/ч.

>>> Вы: расскажи про Python
<<< Агент: Готово. Результаты Википедии по запросу 'Python':
- Python: Python (МФА: [ˈpaɪθ(ə)n]; ...) — мультипарадигменный высокоуровневый язык программирования общего назначения
- Python (значения): ... Настоящие питоны — род змей из семейства питонов. ...
- Монти Пайтон: «Мо́нти Па́йтон» — комик-группа из Великобритании ...

>>> Вы: который сейчас час?
<<< Агент: Готово. 2026-12-22 16:07:11 (вторник, Asia/Yekaterinburg)

=== Сохранённая в БД история диалога (память) ===
[Вы] посчитай 12 * 8 + 2
[Агент] Готово. 12 * 8 + 2 = 98
[Вы] какая погода в Сочи?
[Агент] Готово. Погода в Сочи (Россия): 14.8 °C, ...
...
Всего сообщений в памяти: 8. Лог записан в logs/agent.log.
```
