from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
from database import ensure_user, set_language, get_profile
from i18n import t, SUPPORTED
from handlers.keyboards import build_menu   # NEW

LANG_NAMES = {"en": "English", "fr": "Français", "es": "Español",
              "de": "Deutsch", "ar": "العربية"}

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await ensure_user(uid)
    kb = [[InlineKeyboardButton(LANG_NAMES[l], callback_data=f"lang:{l}")] for l in SUPPORTED]
    await update.message.reply_text(
        t("en", "welcome"),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(kb),
    )

async def language_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prof = await get_profile(uid)
    kb = [[InlineKeyboardButton(LANG_NAMES[l], callback_data=f"lang:{l}")] for l in SUPPORTED]
    await update.message.reply_text(
        t(prof.language, "choose_language"),
        reply_markup=InlineKeyboardMarkup(kb),
    )

async def lang_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = q.data.split(":")[1]
    uid = update.effective_user.id
    await ensure_user(uid)
    await set_language(uid, lang)
    await q.edit_message_text(t(lang, "language_set"))
    # NEW: attach the persistent keyboard with the chosen language
    await q.message.reply_text(
        t(lang, "menu_header"),
        reply_markup=build_menu(lang),
    )

async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prof = await get_profile(uid)
    await update.message.reply_text(t(prof.language, "help"), parse_mode="Markdown")

def register(app):
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("language", language_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(lang_cb, pattern=r"^lang:"))
