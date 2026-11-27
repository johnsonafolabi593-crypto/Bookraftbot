from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
from database import get_profile, get_reading_list, remove_from_list, get_history
from i18n import t
from catalogue import BOOKS_BY_ID

async def mylist_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prof = await get_profile(uid)
    ids = await get_reading_list(uid)
    if not ids:
        await update.message.reply_text(t(prof.language, "list_empty"))
        return
    await update.message.reply_text(t(prof.language, "list_header"), parse_mode="Markdown")
    for i, bid in enumerate(ids, 1):
        b = BOOKS_BY_ID.get(bid)
        if not b:
            continue
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🗑 Remove", callback_data=f"rem:{bid}")
        ]])
        await update.message.reply_text(
            f"{i}. *{b.title}* — _{b.author}_\n{b.genre} • {b.language}"
            + (f" • {b.pages} pp" if b.pages else ""),
            parse_mode="Markdown",
            reply_markup=kb,
        )

async def history_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prof = await get_profile(uid)
    ids = await get_history(uid, 10)
    if not ids:
        await update.message.reply_text(t(prof.language, "history_empty"))
        return
    await update.message.reply_text(t(prof.language, "history_header"), parse_mode="Markdown")
    for i, bid in enumerate(ids, 1):
        b = BOOKS_BY_ID.get(bid)
        if b:
            await update.message.reply_text(f"{i}. *{b.title}* — _{b.author}_", parse_mode="Markdown")

async def remove_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = update.effective_user.id
    bid = int(q.data.split(":")[1])
    prof = await get_profile(uid)
    await remove_from_list(uid, bid)
    await q.message.reply_text(t(prof.language, "removed"))

def register(app):
    app.add_handler(CommandHandler("mylist", mylist_cmd))
    app.add_handler(CommandHandler("history", history_cmd))
    app.add_handler(CallbackQueryHandler(remove_cb, pattern=r"^rem:"))
