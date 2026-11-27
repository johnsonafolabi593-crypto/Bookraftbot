from telegram import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardButton, InlineKeyboardMarkup,
)
from i18n import t

MENU_BUTTONS = [
    ("btn_recommend", "recommend"),
    ("btn_surprise",  "surprise"),
    ("btn_search",    "search"),
    ("btn_list",      "mylist"),
    ("btn_history",   "history"),
    ("btn_prefs",     "preferences"),
    ("btn_daily",     "daily"),
    ("btn_language",  "language"),
    ("btn_help",      "help"),
]

def build_menu(lang: str) -> ReplyKeyboardMarkup:
    labels = [t(lang, key) for key, _ in MENU_BUTTONS]
    rows = [labels[i:i + 2] for i in range(0, len(labels), 2)]
    return ReplyKeyboardMarkup(
        [[KeyboardButton(x) for x in row] for row in rows],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=t(lang, "menu_header"),
    )

def back_to_menu_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang, "btn_main_menu"), callback_data="menu:home"),
    ]])
