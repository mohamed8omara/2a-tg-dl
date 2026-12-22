"""Application wiring: handlers, commands, polling."""

from __future__ import annotations

import logging

from telegram import BotCommand, Update
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

from .config import Config
from .handlers import Bot

log = logging.getLogger(__name__)

COMMANDS = [
    BotCommand("start", "ابدأ من هنا"),
    BotCommand("help", "طريقة الاستخدام والحدود"),
    BotCommand("id", "رقم حسابك على تلجرام"),
    BotCommand("adduser", "السماح لحد تاني (للمالك)"),
    BotCommand("deluser", "إلغاء السماح (للمالك)"),
    BotCommand("ping", "اختبار إن البوت شغّال"),
]


def build_application(cfg: Config) -> Application:
    builder = ApplicationBuilder().token(cfg.bot_token)
    if cfg.telegram_api_base:
        builder = builder.base_url(cfg.telegram_api_base).base_file_url(
            cfg.telegram_api_base
        )
    app = builder.concurrent_updates(True).build()

    handlers = Bot(cfg)
    app.bot_data["handlers"] = handlers

    app.add_handler(CommandHandler("start", handlers.start))
    app.add_handler(CommandHandler("help", handlers.help))
    app.add_handler(CommandHandler("id", handlers.whoami))
    app.add_handler(CommandHandler("ping", handlers.ping))
    app.add_handler(CommandHandler("adduser", handlers.adduser))
    app.add_handler(CommandHandler("deluser", handlers.deluser))
    app.add_handler(CallbackQueryHandler(handlers.on_callback))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.on_message)
    )
    app.post_init = _post_init
    return app


async def _post_init(app: Application) -> None:
    try:
        await app.bot.set_my_commands(COMMANDS)
        me = await app.bot.get_me()
        log.info("البوت شغّال: @%s", me.username)
    except Exception:  # noqa: BLE001
        log.exception("مش قادر أسجل الأوامر")


def run(cfg: Config) -> None:
    app = build_application(cfg)
    log.info("بدأت التشغيل… (Ctrl+C للإيقاف)")
    app.run_polling(
        drop_pending_updates=True,
        allowed_updates=Update.ALL_TYPES,
        close_loop=False,
    )
