from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def admin_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Добавить товар"), KeyboardButton(text="📋 Список товаров")],
            [KeyboardButton(text="📦 Заказы"), KeyboardButton(text="📊 Статистика")],
            [KeyboardButton(text="🟢 Приём заказов")],
            [KeyboardButton(text="⚙️ Настройки"), KeyboardButton(text="⬅️ Главное меню")],
        ],
        resize_keyboard=True,
    )
