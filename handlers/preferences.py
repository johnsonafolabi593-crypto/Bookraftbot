from telegram import Update
from telegram.ext import ContextTypes, CommandHandler
from database import get_profile
from i18n import t

async def prefs_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p = await get_profile(uid)
    lang = p.language
    if not p.genres and not p.purpose:
        await update.message.reply_text(t(lang, "prefs_empty"))
        return
    text = (
        f"{t(lang, 'prefs_header')}\n\n"
        f"Genres: {', '.join(p.genres) or '—'}\n"
        f"Purpose: {p.purpose or '—'}\n"
        f"Fiction pref: {p.fiction_pref}\n"
        f"Experience: {p.experience}\n"
        f"Length: {p.length}\n"
        f"Authors/books: {', '.join(p.authors) or '—'}\n"
        f"Goal: {p.goal or '—'}\n"
        f"Book language: {p.book_language}\n"
        f"Avoid: {', '.join(p.avoid) or '—'}\n"
        f"Daily recommendations: {'ON' if p.daily_opt_in else 'OFF'}"
    )
    await update.message.reply_text(text, parse_mode="Markdown")

def register(app):
    app.add_handler(CommandHandler("preferences", prefs_cmd))
