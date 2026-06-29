from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from bot.database.database import SessionLocal
from bot.database import queries
from bot.handlers.common import product_card
from bot.keyboards.inline_keyboards import categories_keyboard, product_keyboard, products_keyboard


router = Router()


@router.message(F.text == "🛍 Каталог")
async def show_catalog(message: Message) -> None:
    async with SessionLocal() as session:
        categories = await queries.list_categories(session)
    await message.answer("Выберите категорию:", reply_markup=categories_keyboard(categories))


@router.callback_query(F.data == "catalog")
async def catalog_callback(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        categories = await queries.list_categories(session)
    await callback.message.edit_text("Выберите категорию:", reply_markup=categories_keyboard(categories))
    await callback.answer()


@router.callback_query(F.data.startswith("cat:"))
async def show_category_products(callback: CallbackQuery) -> None:
    category_id = int(callback.data.split(":")[1])
    async with SessionLocal() as session:
        products = await queries.list_products_by_category(session, category_id)
    if not products:
        await callback.message.edit_text("В этой категории пока нет товаров.", reply_markup=products_keyboard([]))
    else:
        await callback.message.edit_text("Выберите товар:", reply_markup=products_keyboard(products))
    await callback.answer()


@router.callback_query(F.data.startswith("product:"))
async def show_product(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[1])
    async with SessionLocal() as session:
        product = await queries.get_product(session, product_id)
    if not product:
        await callback.answer("Товар не найден.", show_alert=True)
        return

    text = product_card(product)
    keyboard = product_keyboard(product.id)
    if product.photo_file_id:
        await callback.message.answer_photo(product.photo_file_id, caption=text, reply_markup=keyboard)
    else:
        await callback.message.answer(text, reply_markup=keyboard)
    await callback.answer()
