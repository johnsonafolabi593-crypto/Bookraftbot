from telegram import Update
from telegram.ext import (
    ContextTypes, MessageHandler, CallbackQueryHandler, filters,
)
from database import get_profile, ensure_user
from i18n import t
from handlers.keyboards import build_menu, back_to_menu_kb

# Route label-key -> the exact callback used for the slash command.
from handlers.start import language_cmd, help_cmd
from handlers.recommendations import recommend_cmd, surprise_cmd
from handlers.search import search_cmd
from handlers.reading_list import mylist_cmd, history_cmd
from handlers.preferences import prefs_cmd
from handlers.daily import daily_cmd
from handlers.questionnaire import begin as recommend_begin


MENU_ROUTES = {
    "btn_recommend": recommend_begin,
    "btn_surprise":  surprise_cmd,
    "btn_search":    search_cmd,
    "btn_list":      mylist_cmd,
    "btn_history":   history_cmd,
    "btn_prefs":     prefs_cmd,
    "btn_daily":     daily_cmd,
    "btn_language":  language_cmd,
    "btn_help":      help_cmd,
}


async def show_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await ensure_user(uid)
    prof = await get_profile(uid)
    target = update.callback_query.message if update.callback_query else update.message
    await target.reply_text(
        t(prof.language, "menu_header"),
        reply_markup=build_menu(prof.language),
    )


async def menu_router(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await ensure_user(uid)
    prof = await get_profile(uid)
    text = (update.message.text or "").strip()

    routes = {t(prof.language, key): fn for key, fn in MENU_ROUTES.items()}
    handler_fn = routes.get(text)
    if not handler_fn:
        return
    await handler_fn(update, ctx)


async def menu_home_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = update.effective_user.id
    prof = await get_profile(uid)
    await q.message.reply_text(
        t(prof.language, "menu_header"),
        reply_markup=build_menu(prof.language),
    )


def register(app):
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, menu_router),
        group=1,
    )
    app.add_handler(CallbackQueryHandler(menu_home_cb, pattern=r"^menu:home$"))
