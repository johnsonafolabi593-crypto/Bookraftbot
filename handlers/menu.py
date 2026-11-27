"""
Persistent reply-keyboard navigation + router.

Every button label used on the reply keyboard is mapped to the same
handler functions already registered for the slash commands, so behaviour
is identical whether the user taps a button or types the command.
"""
from telegram import (
    Update, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
)
from telegram.ext import ContextTypes, MessageHandler, CommandHandler, filters
from database import get_profile, ensure_user
from i18n import t

# Stable button -> command mapping (labels are i18n'd, keys are internal)
MENU_BUTTONS = [
    ("btn_recommend", "/recommend"),
    ("btn_surprise",  "/surprise"),
    ("btn_search",    "/search"),
    ("btn_list",      "/mylist"),
    ("btn_history",   "/history"),
    ("btn_prefs",     "/preferences"),
    ("btn_daily",     "/daily"),
    ("btn_language",  "/language"),
    ("btn_help",      "/help"),
]

def build_menu(lang: str) -> ReplyKeyboardMarkup:
    """Return a 2-column reply keyboard, always visible at the bottom."""
    labels = [t(lang, key) for key, _ in MENU_BUTTONS]
    # 2 buttons per row
    rows = [labels[i:i + 2] for i in range(0, len(labels), 2)]
    return ReplyKeyboardMarkup(
        [[KeyboardButton(x) for x in row] for row in rows],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=t(lang, "menu_header"),
    )

# Reverse-lookup: given a (localized) button label, return the command
def _label_to_cmd(lang: str) -> dict[str, str]:
    return {t(lang, key): cmd for key, cmd in MENU_BUTTONS}


async def show_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Call this from any command to (re)present the persistent keyboard."""
    uid = update.effective_user.id
    await ensure_user(uid)
    prof = await get_profile(uid)
    msg = update.effective_message
    # For callback queries, reply to the message; for normal messages, reply directly.
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.reply_text(
            t(prof.language, "menu_header"),
            reply_markup=build_menu(prof.language),
        )
    else:
        await msg.reply_text(
            t(prof.language, "menu_header"),
            reply_markup=build_menu(prof.language),
        )


async def menu_router(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Intercept any plain-text message that matches a menu button label and
    dispatch to the matching command handler function from ctx.application."""
    uid = update.effective_user.id
    await ensure_user(uid)
    prof = await get_profile(uid)
    text = (update.message.text or "").strip()

    cmd = _label_to_cmd(prof.language).get(text)
    if not cmd:
        return  # not a menu label; let other handlers run

    # Dispatch: look up the command handler registered on the application.
    handlers = ctx.application.handlers[0]  # group 0 holds our command handlers
    for h in handlers:
        if isinstance(h, CommandHandler) and cmd in h.commands:
            return await h.callback(update, ctx)
    # fallback (should not happen)
    await update.message.reply_text(
        f"Command {cmd} is not available yet."
    )


def register(app):
    # Group 1 — runs AFTER other group-0 handlers so /start, /help etc. still work
    # even if the user types a command rather than pressing a button.
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, menu_router),
        group=1,
    )
