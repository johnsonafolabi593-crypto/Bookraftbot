import asyncio
import logging
from datetime import datetime, timezone

from telegram.ext import Application
from config import DAILY_HOUR_UTC
from database import users_with_daily, get_profile, add_history
from recommender import recommend
from handlers.recommendations import _fmt_book, _book_kb

log = logging.getLogger(__name__)

async def daily_loop(app: Application):
    """Runs once per day at DAILY_HOUR_UTC."""
    while True:
        now = datetime.now(timezone.utc)
        target = now.replace(hour=DAILY_HOUR_UTC, minute=0, second=0, microsecond=0)
        if target <= now:
            target = target.replace(day=now.day + 1) if now.day < 28 else target
        sleep_for = (target - now).total_seconds()
        log.info("Daily loop sleeping %.0fs until %s", sleep_for, target)
        await asyncio.sleep(sleep_for)

        try:
            user_ids = await users_with_daily()
            log.info("Sending daily recs to %d users", len(user_ids))
            for uid in user_ids:
                try:
                    p = await get_profile(uid)
                    recs = recommend(p, 1)
                    if not recs:
                        continue
                    book, score, reasons = recs[0]
                    await app.bot.send_message(
                        uid,
                        "🔔 *Daily pick*\n\n" + _fmt_book(p.language, book, score, reasons),
                        parse_mode="Markdown",
                        reply_markup=_book_kb(p.language, book.id),
                    )
                    await add_history(uid, [book.id])
                    await asyncio.sleep(0.05)  # gentle rate limiting
                except Exception as e:
                    log.warning("Daily send to %s failed: %s", uid, e)
        except Exception as e:
            log.exception("Daily loop error: %s", e)
