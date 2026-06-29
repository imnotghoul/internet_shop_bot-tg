from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from bot.database import queries
from bot.database.database import SessionLocal
from bot.handlers.common import current_user, current_user_from_telegram
from bot.keyboards.inline_keyboards import favorites_keyboard


router = Router()


@router.message(F.text == "⭐ Избранное")
async def show_favorites(message: Message) -> None:
    async with SessionLocal() as session:
        user = await current_user(message, session)
        products = await queries.list_favorites(session, user)
    if not products:
        await message.answer("В избранном пока нет товаров.")
        return
    await message.answer("⭐ Избранное:", reply_markup=favorites_keyboard(products))


@router.callback_query(F.data.startswith("fav:add:"))
async def add_favorite(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        added = await queries.add_to_favorites(session, user, product_id)
    await callback.answer("Добавлено в избранное." if added else "Уже есть в избранном.")


@router.callback_query(F.data.startswith("fav:remove:"))
async def remove_favorite(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        await queries.remove_from_favorites(session, user, product_id)
        products = await queries.list_favorites(session, user)
    await callback.answer("Удалено из избранного.")
    if products:
        await callback.message.edit_text("⭐ Избранное:", reply_markup=favorites_keyboard(products))
    else:
        await callback.message.edit_text("В избранном пока нет товаров.")
