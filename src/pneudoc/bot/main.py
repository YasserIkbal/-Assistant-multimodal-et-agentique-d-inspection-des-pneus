"""Bot Telegram (python-telegram-bot). Variables : TELEGRAM_BOT_TOKEN, PNEUDOC_API_URL, BOT_SERVICE_KEY."""
from __future__ import annotations

import os

import httpx
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from .logic import BotLogic

COMMANDS = ["start", "help", "ask", "analyze", "history", "tickets", "create_ticket", "approve", "cancel"]


def build_application() -> Application:
    token = os.environ["TELEGRAM_BOT_TOKEN"]  # jamais dans Git ni dans les journaux
    api = httpx.Client(base_url=os.getenv("PNEUDOC_API_URL", "http://localhost:8080"), timeout=120,
                       headers={"X-Bot-Key": os.environ["BOT_SERVICE_KEY"]})
    logic = BotLogic(api)

    async def on_command(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        msg = update.effective_message
        cmd = (msg.text or msg.caption or "").split()[0].lstrip("/").split("@")[0]
        args = " ".join(ctx.args) if ctx.args else ""
        photo = None
        if msg.photo:
            f = await msg.photo[-1].get_file()
            photo = bytes(await f.download_as_bytearray())
        reply = logic.handle(update.effective_user.id, cmd, args, photo)
        await msg.reply_text(reply[:4000])

    async def on_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        msg = update.effective_message
        f = await msg.photo[-1].get_file()
        photo = bytes(await f.download_as_bytearray())
        await msg.reply_text(logic.handle(update.effective_user.id, "analyze", msg.caption or "", photo)[:4000])

    app = Application.builder().token(token).build()
    for c in COMMANDS:
        app.add_handler(CommandHandler(c, on_command))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    return app


if __name__ == "__main__":
    build_application().run_polling()
