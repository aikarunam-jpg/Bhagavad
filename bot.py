import asyncio
import logging
import os
import aiohttp
from maxapi import Bot as MaxBot, Dispatcher as MaxDispatcher, F
from maxapi.types import MessageCreated
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import html  # добавьте в начало файла, если ещё нет

async def handle_telegram(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply = await get_reply(update.message.text)
    # Экранируем <, >, & чтобы Telegram не отклонял сообщение
    safe_reply = html.escape(reply.replace("*", ""))
    await update.message.reply_text(safe_reply, parse_mode="HTML")

# --- НАСТРОЙКИ (Берутся из переменных окружения Railway) ---
MAX_TOKEN = os.environ.get("MAX_TOKEN")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")

logging.basicConfig(level=logging.INFO)

# --- ЛОГИКА БХАГАВАД-ГИТЫ (Общая для обеих платформ) ---
INSTRUCTION = (
    "🪷 *Бхагавад-гита как она есть*\n"
    "_(перевод А.Ч. Бхактиведанты Свами Прабхупады)_\n\n"
    "Отправьте номер стиха в формате:\n"
    "👉 *глава.стих* — например: `2.47`"
)

async def fetch_verse(ref: str, lang: str = "ru"):
    url = f"https://vedabase.cc/api/v1/verse/{ref}?lang={lang}"
    timeout = aiohttp.ClientTimeout(total=10)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    return await resp.json()
    except Exception as e:
        logging.error(f"Ошибка запроса к API: {e}")
    return None

def format_verse(ref: str, data: dict) -> str:
    devanagari = (data.get("devanagari") or "").strip()
    synonyms = (data.get("synonyms") or "").strip()
    translation = (data.get("translation") or "").strip()
    dev_lines = [line.lstrip("> ").rstrip() for line in devanagari.splitlines()]
    devanagari = "\n".join(line for line in dev_lines if line)
    return (
        f"🪷 ━━━━━━━━━━━━━━━━ 🪷\n"
        f"📜 *Бхагавад-гита {ref.replace('bg/', '').replace('/', '.')}*\n"
        f"🪷 ━━━━━━━━━━━━━━━━ 🪷\n\n"
        f"🕉️ *Санскрит:*\n{devanagari}\n\n"
        f"📖 *Пословный перевод:*\n{synonyms}\n\n"
        f"✨ *Перевод:*\n{translation}\n\n"
        f"🪷 ━━━━━━━━━━━━━━━━ 🪷"
    )

async def get_reply(user_input: str) -> str:
    user_input = user_input.strip()
    if user_input.lower() in ("/start", "start", "начать", "помощь", "/help"):
        return INSTRUCTION
    if "." in user_input:
        parts = user_input.split(".")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            ref = f"bg/{parts[0]}/{parts[1]}"
        else:
            return "⚠️ Введите в формате: *2.47* (глава.стих)"
    else:
        return "⚠️ Введите в формате: *2.47* (глава.стих)"
    data = await fetch_verse(ref)
    if not data:
        return f"❌ Стих *{user_input}* не найден."
    return format_verse(ref, data)

# --- ЗАПУСК MAX ---
max_bot = MaxBot(MAX_TOKEN)
max_dp = MaxDispatcher()

@max_dp.message_created(F.message.body.text)
async def handle_max(event: MessageCreated):
    reply = await get_reply(event.message.body.text)
    await event.message.answer(reply)

async def run_max():
    logging.info("MAX бот запущен...")
    await max_dp.start_polling(max_bot)

# --- ЗАПУСК TELEGRAM ---
async def handle_telegram(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply = await get_reply(update.message.text)
    # Telegram требует экранирования Markdown, используем HTML для надежности
    await update.message.reply_text(reply.replace("*", ""), parse_mode="HTML")

async def run_telegram():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", handle_telegram))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_telegram))
    logging.info("Telegram бот запущен...")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait() # Бесконечное ожидание

# --- ГЛАВНЫЙ ЗАПУСК ---
async def main():
    await asyncio.gather(run_max(), run_telegram())

if __name__ == "__main__":
    asyncio.run(main())