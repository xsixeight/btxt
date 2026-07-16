"""Применение промта к транскрибации и извлечение оценок встречи."""

import re

import config
from openai_client import client as _client

with open(config.PROMPT_PATH, "r", encoding="utf-8") as f:
    ANALYSIS_PROMPT = f.read()


def summarize_meeting(transcript: str) -> str:
    """Отправляет транскрибацию в модель вместе с промтом, возвращает готовую сводку."""
    response = _client.chat.completions.create(
        model=config.OPENAI_SUMMARY_MODEL,
        messages=[
            {"role": "system", "content": ANALYSIS_PROMPT},
            {"role": "user", "content": transcript},
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content.strip()


def parse_scores(summary_text: str) -> dict:
    """
    Достаёт из готовой сводки оценки по каждому критерию (X/10).
    Работает по тексту, который сама модель напечатала в разделе
    "🏆 Справочно для финансиста" — не требует отдельного вызова модели.
    Если какой-то критерий не найден (модель отклонилась от шаблона),
    значение будет None — это лучше, чем тихо подставить неверную цифру.
    """
    scores = {}
    for criterion in config.EVALUATION_CRITERIA:
        pattern = rf"{re.escape(criterion)}\s*[—\-:]\s*(\d{{1,2}})\s*/\s*10"
        match = re.search(pattern, summary_text)
        scores[criterion] = int(match.group(1)) if match else None
    return scores
