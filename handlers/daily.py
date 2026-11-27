from telegram import Update
from telegram.ext import ContextTypes, CommandHandler
from database import get_profile, set_daily
from i18n import t

async def daily_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p = await get_profile(uid)
    new_state = not p.daily_opt_in
    await set_daily(uid, new_state)
    await update.message.reply_text(
        t(p.language, "daily_on" if new_state else "daily_off")
    )

def register(app):
    app.add_handler(CommandHandler("daily", daily_cmd))
