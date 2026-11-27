import asyncio
import logging

from telegram.ext import Application

from config import TELEGRAM_BOT_TOKEN
from database import init_pool, close_pool, create_schema
from daily import daily_loop

from handlers import start as h_start
from handlers import questionnaire as h_question
from handlers import recommendations as h_recs
from handlers import search as h_search
from handlers import reading_list as h_list
from handlers import preferences as h_prefs
from handlers import daily as h_daily
from handlers import menu as h_menu

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("bookraft")


async def on_startup(app: Application):
    await init_pool()
    await create_schema()
    app.create_task(daily_loop(app))
    log.info("BookRaftBot started")


async def on_shutdown(app: Application):
    await close_pool()
    log.info("BookRaftBot stopped")


def build_app() -> Application:
    app = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(on_startup)
        .post_shutdown(on_shutdown)
        .build()
    )
    h_start.register(app)
    h_question.register(app)
    h_recs.register(app)
    h_search.register(app)
    h_list.register(app)
    h_prefs.register(app)
    h_daily.register(app)
    h_menu.register(app)
    return app


def main():
    app = build_app()
    log.info("Starting long polling…")
    app.run_polling(allowed_updates=None, drop_pending_updates=True)


if __name__ == "__main__":
    main()
