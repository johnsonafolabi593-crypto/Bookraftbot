from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, MessageHandler, filters
from database import get_profile
from i18n import t
from recommender import search
from catalogue import BOOKS_BY_ID
from .recommendations import _fmt_book, _book_kb

WAITING = "search_waiting"

async def search_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prof = await get_profile(uid)
    ctx.user_data[WAITING] = True
    await update.message.reply_text(t(prof.language, "search_prompt"))

async def do_search(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.user_data.get(WAITING):
        return
    ctx.user_data.pop(WAITING, None)
    uid = update.effective_user.id
    prof = await get_profile(uid)
    results = search(update.message.text or "")
    if not results:
        await update.message.reply_text(t(prof.language, "search_none"))
        return
    for b in results:
        await update.message.reply_text(
            _fmt_book(prof.language, b, 0, []),
            parse_mode="Markdown",
            reply_markup=_book_kb(prof.language, b.id),
        )

def register(app):
    app.add_handler(CommandHandler("search", search_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, do_search), group=1)
