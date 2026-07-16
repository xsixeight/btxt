"""
Конфигурация бота. Все значения приходят из переменных окружения —
на Amvera их нужно задать в разделе проекта "Переменные" (Variables),
секреты (токены/ключи) — как Secret, не как обычную переменную.

Обязательные переменные:
  TELEGRAM_BOT_TOKEN            — токен бота от @BotFather
  OPENAI_API_KEY                 — ключ OpenAI (применение промта к транскрибации)
  GOOGLE_SHEET_ID                 — ID таблицы (из URL:
                                    https://docs.google.com/spreadsheets/d/<ID>/edit)
  GOOGLE_SERVICE_ACCOUNT_JSON_B64 — содержимое JSON-ключа сервисного аккаунта
                                    Google, закодированное в base64 (см. README —
                                    поле "Секрет" на Amvera не пропускает кавычки,
                                    поэтому сырой JSON туда не вставить)

Необязательные:
  GOOGLE_SHEET_WORKSHEET         — имя листа в таблице (по умолчанию "Sheet1")
  OPENAI_SUMMARY_MODEL           — модель для сводки (по умолчанию "gpt-4o")
  GOOGLE_SERVICE_ACCOUNT_JSON     — для локального запуска можно вместо base64
                                    задать сырой JSON напрямую (в .env кавычки
                                    не проблема)
"""

import base64
import os

try:
    # Только для локального запуска: подхватывает .env, если он есть рядом.
    # На Amvera переменные приходят из окружения контейнера напрямую,
    # .env туда не заливается (и не должен — там секреты).
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Не задана обязательная переменная окружения: {name}. "
            f"Добавьте её в настройках проекта на Amvera (Variables/Secrets)."
        )
    return value


def _load_google_service_account_json() -> str:
    # Предпочитаем base64-вариант (обязателен на Amvera из-за ограничения
    # поля "Секрет" на кавычки). Сырой JSON — запасной путь для локального .env.
    b64_value = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON_B64")
    if b64_value:
        try:
            return base64.b64decode(b64_value).decode("utf-8")
        except Exception as exc:
            raise RuntimeError(
                f"GOOGLE_SERVICE_ACCOUNT_JSON_B64 не удалось декодировать как base64: {exc}"
            )
    raw_value = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if raw_value:
        return raw_value
    raise RuntimeError(
        "Не задана переменная окружения GOOGLE_SERVICE_ACCOUNT_JSON_B64 "
        "(или GOOGLE_SERVICE_ACCOUNT_JSON для локального запуска). "
        "Добавьте её в настройках проекта на Amvera."
    )


TELEGRAM_BOT_TOKEN = _require("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = _require("OPENAI_API_KEY")
GOOGLE_SHEET_ID = _require("GOOGLE_SHEET_ID")
GOOGLE_SERVICE_ACCOUNT_JSON = _load_google_service_account_json()

GOOGLE_SHEET_WORKSHEET = os.environ.get("GOOGLE_SHEET_WORKSHEET", "Sheet1")
OPENAI_SUMMARY_MODEL = os.environ.get("OPENAI_SUMMARY_MODEL", "gpt-4o")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROMPT_PATH = os.path.join(BASE_DIR, "prompts", "meeting_summary_prompt.txt")

# Критерии оценки встречи — порядок и точный текст должны совпадать
# с формулировками в prompts/meeting_summary_prompt.txt, чтобы парсер
# оценок (summarize.parse_scores) мог их найти в ответе модели.
EVALUATION_CRITERIA = [
    "Структура встречи",
    "Управление разговором",
    "Выявление потребностей",
    "Подбор конкретных решений",
    "Фиксация договоренностей",
]
