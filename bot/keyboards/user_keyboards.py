from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🛍 Каталог"), KeyboardButton(text="🛒 Корзина")],
            [KeyboardButton(text="⭐ Избранное"), KeyboardButton(text="📦 Мои заказы")],
            [KeyboardButton(text="🔎 Поиск"), KeyboardButton(text="ℹ️ Помощь")],
        ],
        resize_keyboard=True,
    )
