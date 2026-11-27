import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes, CommandHandler, MessageHandler, filters, ConversationHandler,
)
from database import get_profile, save_profile, ensure_user, add_history
from i18n import t, SUPPORTED
from recommender import recommend
from .recommendations import send_recommendations

(
    GENRES, PURPOSE, FICTION, EXPERIENCE, LENGTH, AUTHORS, GOAL, BOOK_LANG, AVOID
) = range(9)

def _split(s: str):
    return [x.strip() for x in s.split(",") if x.strip() and x.strip().lower() != "none"]

async def begin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await ensure_user(uid)
    prof = await get_profile(uid)
    ctx.user_data["profile"] = prof
    await update.message.reply_text(t(prof.language, "q_start"))
    await update.message.reply_text(t(prof.language, "q_genres"))
    return GENRES

async def genres(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    p.genres = _split(update.message.text)
    await update.message.reply_text(t(p.language, "q_purpose"))
    return PURPOSE

async def purpose(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    p.purpose = update.message.text.strip()
    await update.message.reply_text(t(p.language, "q_fiction"))
    return FICTION

async def fiction(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    v = update.message.text.strip().lower()
    p.fiction_pref = v if v in ("fiction", "nonfiction", "both") else "both"
    await update.message.reply_text(t(p.language, "q_experience"))
    return EXPERIENCE

async def experience(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    v = update.message.text.strip().lower()
    p.experience = v if v in ("beginner", "intermediate", "advanced") else "intermediate"
    await update.message.reply_text(t(p.language, "q_length"))
    return LENGTH

async def length(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    v = update.message.text.strip().lower()
    p.length = v if v in ("short", "medium", "long") else "medium"
    await update.message.reply_text(t(p.language, "q_authors"))
    return AUTHORS

async def authors(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    p.authors = _split(update.message.text)
    await update.message.reply_text(t(p.language, "q_goal"))
    return GOAL

async def goal(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    p.goal = update.message.text.strip()
    await update.message.reply_text(t(p.language, "q_language"))
    return BOOK_LANG

async def book_lang(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    p.book_language = update.message.text.strip().lower() or "english"
    await update.message.reply_text(t(p.language, "q_avoid"))
    return AVOID

async def avoid(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = ctx.user_data["profile"]
    p.avoid = _split(update.message.text)
    await save_profile(p)
    await update.message.reply_text(t(p.language, "profile_saved"))
    recs = recommend(p, 5)
    if not recs:
        await update.message.reply_text(t(p.language, "no_matches"))
    else:
        await send_recommendations(update, ctx, recs)
        await add_history(p.user_id, [b.id for b, _, _ in recs])
    ctx.user_data.pop("profile", None)
    return ConversationHandler.END

async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.pop("profile", None)
    return ConversationHandler.END


def _button_labels_for(key: str) -> set[str]:
    return {t(lang, key) for lang in SUPPORTED}

def register(app):
    entry_texts = _button_labels_for("btn_recommend")
    entry_pattern = "^(" + "|".join(re.escape(e) for e in entry_texts) + ")$"

    conv = ConversationHandler(
        entry_points=[
            CommandHandler("recommend", begin),
            MessageHandler(filters.TEXT & filters.Regex(entry_pattern), begin),
        ],
        states={
            GENRES:     [MessageHandler(filters.TEXT & ~filters.COMMAND, genres)],
            PURPOSE:    [MessageHandler(filters.TEXT & ~filters.COMMAND, purpose)],
            FICTION:    [MessageHandler(filters.TEXT & ~filters.COMMAND, fiction)],
            EXPERIENCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, experience)],
            LENGTH:     [MessageHandler(filters.TEXT & ~filters.COMMAND, length)],
            AUTHORS:    [MessageHandler(filters.TEXT & ~filters.COMMAND, authors)],
            GOAL:       [MessageHandler(filters.TEXT & ~filters.COMMAND, goal)],
            BOOK_LANG:  [MessageHandler(filters.TEXT & ~filters.COMMAND, book_lang)],
            AVOID:      [MessageHandler(filters.TEXT & ~filters.COMMAND, avoid)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    # group=0, and registered FIRST so it intercepts the button before menu_router
    app.add_handler(conv, group=0)
