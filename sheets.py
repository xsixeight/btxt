"""Запись строки с оценкой встречи в Google Таблицу."""

import json
from datetime import datetime, timezone, timedelta

import gspread
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

import config

_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

_MSK = timezone(timedelta(hours=3))

_creds_info = json.loads(config.GOOGLE_SERVICE_ACCOUNT_JSON)
_creds = Credentials.from_service_account_info(_creds_info, scopes=_SCOPES)

# trust_env=False — та же причина, что и в openai_client.py: не читать
# системные прокси-настройки ОС (ломается на машинах с локальным SOCKS-прокси).
_session = AuthorizedSession(_creds)
_session.trust_env = False
_gc = gspread.Client(auth=_creds, session=_session)


def _get_worksheet():
    sh = _gc.open_by_key(config.GOOGLE_SHEET_ID)
    try:
        return sh.worksheet(config.GOOGLE_SHEET_WORKSHEET)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(
            title=config.GOOGLE_SHEET_WORKSHEET,
            rows=1000,
            cols=10 + len(config.EVALUATION_CRITERIA),
        )
        ws.append_row(_header_row(), value_input_option="RAW")
        return ws


def _header_row() -> list:
    return [
        "Дата",
        "Telegram ID",
        "Username",
        *config.EVALUATION_CRITERIA,
        "Сводка, отправленная сотруднику",
    ]


def append_report(
    telegram_id: int,
    username: str,
    scores: dict,
    summary_text: str,
) -> None:
    ws = _get_worksheet()
    row = [
        datetime.now(_MSK).strftime("%Y-%m-%d %H:%M:%S"),
        telegram_id,
        username or "",
        *[scores.get(c, "") if scores.get(c) is not None else "" for c in config.EVALUATION_CRITERIA],
        summary_text,
    ]
    ws.append_row(row, value_input_option="RAW")
