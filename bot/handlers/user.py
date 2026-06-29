from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from bot.database.database import SessionLocal
from bot.handlers.common import current_user
from bot.keyboards.user_keyboards import main_menu


router = Router()


@router.message(CommandStart())
async def start(message: Message) -> None:
    async with SessionLocal() as session:
        await current_user(message, session)
    await message.answer(
        "Добро пожаловать в Telegram Shop Bot!\nВыберите раздел в меню.",
        reply_markup=main_menu(),
    )


@router.message(F.text == "ℹ️ Помощь")
async def help_message(message: Message) -> None:
    await message.answer(
        "<b>ℹ️ Помощь</b>\n\n"
        "Каталог: выберите категорию, откройте товар и добавьте его в корзину.\n"
        "Заказ: откройте корзину, нажмите «Оформить заказ» и заполните данные доставки.\n"
        "Связь с админом: напишите владельцу магазина или дождитесь ответа после оформления заказа.",
    )


@router.message(F.text == "⬅️ Главное меню")
async def back_to_main(message: Message) -> None:
    await message.answer("Главное меню", reply_markup=main_menu())
