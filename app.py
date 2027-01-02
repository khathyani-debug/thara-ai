import asyncio
import logging
import os
from google import genai
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("thara-ai")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite").strip()

SYSTEM_INSTRUCTION = (
    "You are Thara AI, developed by MASUM/NTX. "
    "Be helpful, concise, friendly, and clear."
)

genai_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


async def _typing_pulse(bot, chat_id: int, stop_event: asyncio.Event) -> None:
    """মেসেজ তৈরি হওয়ার সময় Telegram-এ typing অ্যানিমেশন চালু রাখে।"""
    while not stop_event.is_set():
        try:
            await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
        except Exception as exc:
            logger.warning("Typing action failed: %s", exc)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=4.0)
        except asyncio.TimeoutError:
            continue


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return

    stop_event = asyncio.Event()
    pulse_task = asyncio.create_task(
        _typing_pulse(context.bot, update.effective_chat.id, stop_event)
    )
    try:
        await asyncio.sleep(0.6)
        await update.message.reply_text(
            "✨ Thara AI চালু আছে! আমাকে যেকোনো প্রশ্ন বা মেসেজ পাঠাতে পারো।"
        )
    finally:
        stop_event.set()
        await pulse_task


def _generate_gemini_reply(prompt: str) -> str:
    if not genai_client:
        raise RuntimeError("GEMINI_API_KEY সেট করা নেই।")

    response = genai_client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config={"system_instruction": SYSTEM_INSTRUCTION},
    )
    return (response.text or "").strip()


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    user_text = update.message.text.strip()
    chat_id = update.effective_chat.id

    status_msg = await update.message.reply_text("⏳ Thara ভাবছে...")
    stop_event = asyncio.Event()
    pulse_task = asyncio.create_task(
        _typing_pulse(context.bot, chat_id, stop_event)
    )

    try:
        reply_text = await asyncio.to_thread(_generate_gemini_reply, user_text)
        if not reply_text:
            reply_text = "দুঃখিত, এই মুহূর্তে কোনো উত্তর তৈরি করতে পারিনি।"

        chunks = [reply_text[i : i + 4000] for i in range(0, len(reply_text), 4000)]
        await status_msg.edit_text(chunks[0])
        for chunk in chunks[1:]:
            await update.message.reply_text(chunk)

    except Exception as exc:
        logger.exception("Error while generating reply: %s", exc)
        await status_msg.edit_text(
            "⚠️ API বা নেটওয়ার্ক সমস্যা হয়েছে। Railway লগ চেক করো।"
        )
    finally:
        stop_event.set()
        await pulse_task


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN সেট করা নেই।")

    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Thara AI bot is running with model: %s", MODEL_NAME)
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
