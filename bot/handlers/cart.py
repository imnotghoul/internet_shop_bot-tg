from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from bot.database.database import SessionLocal
from bot.database import queries
from bot.handlers.common import cart_text, current_user, current_user_from_telegram
from bot.keyboards.inline_keyboards import cart_keyboard


router = Router()


async def send_cart(message: Message, user_id_message: Message | None = None) -> None:
    source = user_id_message or message
    async with SessionLocal() as session:
        user = await current_user(source, session)
        items = await queries.get_cart_items(session, user)
        if not items:
            await message.answer("Корзина пустая.")
            return
        total = queries.calculate_cart_total(items)
        await message.answer(cart_text(items, total), reply_markup=cart_keyboard(items))


@router.message(F.text == "🛒 Корзина")
async def show_cart(message: Message) -> None:
    await send_cart(message)


@router.callback_query(F.data.startswith("cart:add:"))
async def add_to_cart(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        ok, text = await queries.add_to_cart(session, user, product_id)
    await callback.answer(text, show_alert=not ok)


@router.callback_query(F.data.startswith("cart:inc:"))
async def increase_cart(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        ok, text = await queries.change_cart_quantity(session, user, product_id, 1)
        items = await queries.get_cart_items(session, user)
        total = queries.calculate_cart_total(items)
    await callback.answer(text, show_alert=not ok)
    if items:
        await callback.message.edit_text(cart_text(items, total), reply_markup=cart_keyboard(items))
    else:
        await callback.message.edit_text("Корзина пустая.")


@router.callback_query(F.data.startswith("cart:dec:"))
async def decrease_cart(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        ok, text = await queries.change_cart_quantity(session, user, product_id, -1)
        items = await queries.get_cart_items(session, user)
        total = queries.calculate_cart_total(items)
    await callback.answer(text, show_alert=not ok)
    if items:
        await callback.message.edit_text(cart_text(items, total), reply_markup=cart_keyboard(items))
    else:
        await callback.message.edit_text("Корзина пустая.")


@router.callback_query(F.data.startswith("cart:remove:"))
async def remove_cart(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        await queries.remove_from_cart(session, user, product_id)
        items = await queries.get_cart_items(session, user)
        total = queries.calculate_cart_total(items)
    await callback.answer("Товар удалён.")
    if items:
        await callback.message.edit_text(cart_text(items, total), reply_markup=cart_keyboard(items))
    else:
        await callback.message.edit_text("Корзина пустая.")


@router.callback_query(F.data == "cart:clear")
async def clear_cart(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        await queries.clear_cart(session, user)
    await callback.message.edit_text("Корзина очищена.")
    await callback.answer()
