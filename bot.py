"""
Telegram-бот: сотрудник присылает уже готовую текстовую транскрибацию встречи
(.txt файлом или прямо текстовым сообщением), бот применяет фиксированный
промт (prompts/meeting_summary_prompt.txt) через OpenAI GPT, отправляет
сотруднику готовую сводку и параллельно логирует оценку встречи в Google Таблицу.

Запуск: python bot.py
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message

import config
import sheets
import summarize

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("meeting-bot")

bot = Bot(
    token=config.TELEGRAM_BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()

# Лимит стандартного облачного Telegram Bot API на скачивание файла ботом.
TELEGRAM_MAX_FILE_SIZE = 20 * 1024 * 1024

# Кодировки, которые пробуем по очереди при чтении присланного .txt файла.
_ENCODINGS_TO_TRY = ("utf-8-sig", "utf-8", "cp1251")


@dp.message(CommandStart())
async def start_handler(message: Message) -> None:
    await message.answer(
        "Пришлите текстовую транскрибацию встречи — файлом (.txt) или прямо "
        "сообщением — я применю шаблон анализа и пришлю управленческую сводку."
    )


def _decode_text(raw: bytes) -> str:
    for encoding in _ENCODINGS_TO_TRY:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(
        "Не удалось определить кодировку файла — сохраните транскрибацию в UTF-8 и пришлите ещё раз."
    )


async def _process_transcript(message: Message, transcript: str) -> None:
    if not transcript.strip():
        await message.answer("Файл/сообщение пустое — нечего анализировать.")
        return

    status = await message.answer("Формирую сводку по встрече…")

    try:
        summary_text = await asyncio.to_thread(summarize.summarize_meeting, transcript)
        scores = summarize.parse_scores(summary_text)

        await status.edit_text(summary_text)

        username = message.from_user.username or message.from_user.full_name
        await asyncio.to_thread(
            sheets.append_report,
            message.from_user.id,
            username,
            scores,
            summary_text,
        )
    except Exception as exc:  # noqa: BLE001 — сообщаем пользователю и логируем
        log.exception("Ошибка обработки транскрибации от %s", message.from_user.id)
        await status.edit_text(
            "Что-то пошло не так при формировании сводки. Попробуйте ещё раз "
            f"или сообщите администратору.\n\nОшибка: {exc}"
        )


@dp.message(F.document)
async def handle_document(message: Message) -> None:
    doc = message.document
    name = (doc.file_name or "").lower()
    if not name.endswith((".txt", ".md")):
        await message.answer(
            "Пришлите транскрибацию текстовым файлом (.txt) — другие форматы бот не обрабатывает."
        )
        return

    if doc.file_size and doc.file_size > TELEGRAM_MAX_FILE_SIZE:
        await message.answer("Файл больше 20 МБ — это явно не транскрибация одной встречи, проверьте файл.")
        return

    file_bytes = await bot.download(doc.file_id)
    try:
        transcript = _decode_text(file_bytes.read())
    except ValueError as exc:
        await message.answer(str(exc))
        return

    await _process_transcript(message, transcript)


@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(message: Message) -> None:
    # Разрешаем присылать короткую транскрибацию прямо текстом. У Telegram
    # лимит 4096 символов на сообщение — для целой встречи используйте .txt файл.
    await _process_transcript(message, message.text)


async def main() -> None:
    log.info("Бот запускается…")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
