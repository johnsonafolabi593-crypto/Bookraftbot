from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
from database import get_profile, add_to_list, add_history
from i18n import t
from recommender import recommend, surprise, similar
from catalogue import BOOKS_BY_ID

def _fmt_book(lang, book, score, reasons, idx=None):
    prefix = f"*{idx}. {book.title}*" if idx else f"*{book.title}*"
    lines = [
        prefix,
        f"_{book.author}_  •  {book.genre}  •  {book.language}",
        f"📄 {book.pages or '?'} pp  •  🎓 {book.difficulty}"
        + (f"  •  📅 {book.year}" if book.year else ""),
        "",
        book.description,
        "",
        f"*{t(lang,'why')}:* " + "; ".join(reasons) if reasons else "",
    ]
    return "\n".join(l for l in lines if l is not None)

def _book_kb(lang, book_id):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang, "add_to_list"), callback_data=f"add:{book_id}"),
        InlineKeyboardButton(t(lang, "similar"), callback_data=f"sim:{book_id}"),
    ]])

async def send_recommendations(update, ctx, recs):
    msg_target = update.effective_message
    uid = update.effective_user.id
    prof = await get_profile(uid)
    lang = prof.language
    await msg_target.reply_text(t(lang, "rec_header"), parse_mode="Markdown")
    for i, (book, score, reasons) in enumerate(recs, 1):
        await msg_target.reply_text(
            _fmt_book(lang, book, score, reasons, idx=i),
            parse_mode="Markdown",
            reply_markup=_book_kb(lang, book.id),
        )

async def recommend_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prof = await get_profile(uid)
    if not prof.genres and not prof.purpose:
        await update.message.reply_text(
            "You haven't completed the questionnaire. Use /recommend to start it."
        )
        return
    recs = recommend(prof, 5)
    if not recs:
        await update.message.reply_text(t(prof.language, "no_matches"))
        return
    await send_recommendations(update, ctx, recs)
    await add_history(uid, [b.id for b, _, _ in recs])

async def surprise_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    prof = await get_profile(uid)
    res = surprise(prof)
    if not res:
        await update.message.reply_text(t(prof.language, "no_matches"))
        return
    book, score, reasons = res
    await update.message.reply_text(t(prof.language, "surprise_intro"))
    await update.message.reply_text(
        _fmt_book(prof.language, book, score, reasons),
        parse_mode="Markdown",
        reply_markup=_book_kb(prof.language, book.id),
    )
    await add_history(uid, [book.id])

async def add_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = update.effective_user.id
    book_id = int(q.data.split(":")[1])
    prof = await get_profile(uid)
    ok = await add_to_list(uid, book_id)
    await q.message.reply_text(
        t(prof.language, "saved_to_list" if ok else "already_in_list")
    )

async def similar_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = update.effective_user.id
    book_id = int(q.data.split(":")[1])
    prof = await get_profile(uid)
    src = BOOKS_BY_ID.get(book_id)
    recs = similar(book_id)
    if not recs:
        await q.message.reply_text(t(prof.language, "search_none"))
        return
    await q.message.reply_text(f"🔁 Similar to *{src.title}*:", parse_mode="Markdown")
    for b in recs:
        await q.message.reply_text(
            _fmt_book(prof.language, b, 0, []),
            parse_mode="Markdown",
            reply_markup=_book_kb(prof.language, b.id),
        )

def register(app):
    app.add_handler(CommandHandler("surprise", surprise_cmd))
    app.add_handler(CallbackQueryHandler(add_cb, pattern=r"^add:"))
    app.add_handler(CallbackQueryHandler(similar_cb, pattern=r"^sim:"))
