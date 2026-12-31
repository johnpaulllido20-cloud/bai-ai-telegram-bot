"""Async AI-powered Telegram Bot using python-telegram-bot and Google GenAI (Gemini)."""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger("telegram_ai_bot")

TELEGRAM_MAX_LEN = 4096
DEFAULT_MODEL = "gemini-3.8-flash"
DEFAULT_SYSTEM_INSTRUCTION = (
    "You are a helpful, concise, and friendly AI assistant on Telegram. "
    "Reply in the same language the user uses (including Cebuano/Bisaya, Tagalog, or English). "
    "Keep formatting clean and easy to read on mobile."
)


def parse_allowed_user_ids(raw: str) -> set[int]:
    """Parse a comma-separated list of numeric Telegram user IDs."""
    ids: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if part:
            ids.add(int(part))
    return ids


def split_message(text: str, limit: int = TELEGRAM_MAX_LEN) -> list[str]:
    """Split long replies into Telegram-safe chunks, preferring newline boundaries."""
    if not text:
        return ["(Empty response)"]
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    remaining = text
    while len(remaining) > limit:
        split_at = remaining.rfind("\n", 0, limit)
        if split_at == -1 or split_at < limit // 2:
            split_at = remaining.rfind(" ", 0, limit)
        if split_at == -1 or split_at < limit // 2:
            split_at = limit
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


class TelegramAIBot:
    def __init__(
        self,
        gemini_client: genai.Client,
        model: str,
        system_instruction: str,
        allowed_user_ids: set[int],
    ) -> None:
        self.client = gemini_client
        self.model = model
        self.system_instruction = system_instruction
        self.allowed_user_ids = allowed_user_ids
        self.chats: dict[int, Any] = {}
        self.locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

    def _is_authorized(self, update: Update) -> bool:
        if not self.allowed_user_ids:
            return True
        user = update.effective_user
        return user is not None and user.id in self.allowed_user_ids

    def _get_or_create_chat(self, user_id: int) -> Any:
        chat = self.chats.get(user_id)
        if chat is None:
            chat = self.client.aio.chats.create(
                model=self.model,
                config=types.GenerateContentConfig(
                    system_instruction=self.system_instruction,
                ),
            )
            self.chats[user_id] = chat
        return chat

    async def _send_reply(self, update: Update, text: str) -> None:
        message = update.effective_message
        if message is None:
            return
        for chunk in split_message(text):
            await message.reply_text(chunk)

    async def start_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._is_authorized(update):
            await self._send_reply(update, "Pasensya, wala kay permission mogamit ani nga bot.")
            return
        user = update.effective_user
        name = user.first_name if user else "friend"
        await self._send_reply(
            update,
            f"Kumusta, {name}! Ako ang imong AI assistant.\n\n"
            "Ipadala lang ang imong pangutana o litrato (photo) ug tubagon tika.\n\n"
            "Commands:\n"
            "/clear - I-reset ang memory sa atong chat\n"
            "/model - Tan-awa ang gigamit nga AI model\n"
            "/help - Tabang ug lista sa commands",
        )

    async def help_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._is_authorized(update):
            return
        await self._send_reply(
            update,
            "Mga mahimo nako:\n"
            "- Makig-chat ug mahinumdom sa atong conversation\n"
            "- Mobasa ug mosabot og litrato (send photo + caption)\n"
            "- Motubag sa Bisaya, Tagalog, English, o ubang pinulongan\n\n"
            "Commands:\n"
            "/start - Start message\n"
            "/clear - Sugod og bag-ong conversation\n"
            "/model - Active Gemini model",
        )

    async def model_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._is_authorized(update):
            return
        await self._send_reply(update, f"Active model: {self.model}")

    async def clear_cmd(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._is_authorized(update):
            return
        user = update.effective_user
        if user is None:
            return
        async with self.locks[user.id]:
            self.chats.pop(user.id, None)
        await self._send_reply(update, "Na-clear na ang imong chat history. Sugod ta og bag-o!")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._is_authorized(update):
            await self._send_reply(update, "Pasensya, private kini nga bot.")
            return

        message = update.effective_message
        user = update.effective_user
        if message is None or user is None:
            return

        await context.bot.send_chat_action(
            chat_id=message.chat_id,
            action=ChatAction.TYPING,
        )

        try:
            content: Any
            if message.photo:
                largest_photo = message.photo[-1]
                tg_file = await largest_photo.get_file()
                image_bytes = bytes(await tg_file.download_as_bytearray())
                caption = message.caption or "Unsay naa ani nga litrato? I-explain."
                content = [
                    types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
                    caption,
                ]
            elif message.text:
                content = message.text
            else:
                await self._send_reply(
                    update,
                    "Text o litrato (photo) pa lang akong madawat karon.",
                )
                return

            async with self.locks[user.id]:
                chat = self._get_or_create_chat(user.id)
                response = await chat.send_message(content)

            reply_text = response.text or "Wala koy nadawat nga text response gikan sa AI."
            await self._send_reply(update, reply_text)

        except Exception:
            logger.exception("Error handling message for user_id=%s", user.id)
            await self._send_reply(
                update,
                "Naay error sa pagtubag. Palihug sulayi pag-usab taod-taod.",
            )


class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format: str, *args: Any) -> None:  # silence access logs
        return


def start_health_server(port: int) -> HTTPServer:
    """Start a lightweight HTTP health-check server on a daemon thread."""
    server = HTTPServer(("0.0.0.0", port), _HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info("Health-check server listening on port %s", port)
    return server


def main() -> None:
    telegram_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    gemini_api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    system_instruction = os.environ.get("SYSTEM_INSTRUCTION", DEFAULT_SYSTEM_INSTRUCTION)
    allowed_raw = os.environ.get("ALLOWED_USER_IDS", "")
    port_raw = os.environ.get("PORT")

    if not telegram_token:
        raise SystemExit("Missing TELEGRAM_BOT_TOKEN in environment or .env file.")
    if not gemini_api_key:
        raise SystemExit("Missing GEMINI_API_KEY in environment or .env file.")

    if port_raw:
        start_health_server(int(port_raw))

    allowed_user_ids = parse_allowed_user_ids(allowed_raw)
    gemini_client = genai.Client(api_key=gemini_api_key)

    bot = TelegramAIBot(
        gemini_client=gemini_client,
        model=model,
        system_instruction=system_instruction,
        allowed_user_ids=allowed_user_ids,
    )

    app = ApplicationBuilder().token(telegram_token).build()
    app.add_handler(CommandHandler("start", bot.start_cmd))
    app.add_handler(CommandHandler("help", bot.help_cmd))
    app.add_handler(CommandHandler("model", bot.model_cmd))
    app.add_handler(CommandHandler("clear", bot.clear_cmd))
    app.add_handler(
        MessageHandler((filters.TEXT | filters.PHOTO) & ~filters.COMMAND, bot.handle_message)
    )

    logger.info("Starting Telegram AI Bot (model=%s)...", model)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
