from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database import queries
from bot.database.database import SessionLocal
from bot.handlers.common import current_user, current_user_from_telegram, format_price, order_text, product_card
from bot.keyboards.admin_keyboards import admin_menu
from bot.keyboards.inline_keyboards import (
    admin_orders_keyboard,
    admin_product_actions,
    admin_products_keyboard,
    orders_toggle_keyboard,
    order_status_keyboard,
)
from bot.states.admin_states import AddProductForm, EditProductForm


router = Router()


async def is_admin_message(message: Message) -> bool:
    async with SessionLocal() as session:
        user = await current_user(message, session)
        return user.is_admin


async def is_admin_callback(callback: CallbackQuery) -> bool:
    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        return user.is_admin


@router.message(Command("admin"))
async def admin_start(message: Message) -> None:
    if not await is_admin_message(message):
        await message.answer("У вас нет доступа к админ-панели.")
        return
    await message.answer("Админ-панель", reply_markup=admin_menu())


@router.message(F.text == "⚙️ Настройки")
async def admin_settings(message: Message) -> None:
    if not await is_admin_message(message):
        return
    async with SessionLocal() as session:
        settings = await queries.get_shop_settings(session)
    status = "включён" if settings.orders_enabled else "выключен"
    await message.answer(
        "Настройки задаются в файле .env: BOT_TOKEN, ADMIN_IDS, DATABASE_URL.\n"
        f"Приём заказов сейчас: {status}.",
        reply_markup=orders_toggle_keyboard(settings.orders_enabled),
    )


@router.message(F.text == "🟢 Приём заказов")
async def admin_orders_toggle_panel(message: Message) -> None:
    if not await is_admin_message(message):
        return
    async with SessionLocal() as session:
        settings = await queries.get_shop_settings(session)
    status = "включён" if settings.orders_enabled else "выключен"
    await message.answer(
        f"Приём заказов сейчас: {status}.",
        reply_markup=orders_toggle_keyboard(settings.orders_enabled),
    )


@router.callback_query(F.data.startswith("admin:orders:"))
async def admin_toggle_orders(callback: CallbackQuery) -> None:
    if not await is_admin_callback(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    enabled = callback.data.split(":")[2] == "on"
    async with SessionLocal() as session:
        settings = await queries.set_orders_enabled(session, enabled)
    status = "включён" if settings.orders_enabled else "выключен"
    await callback.message.edit_text(
        f"Приём заказов сейчас: {status}.",
        reply_markup=orders_toggle_keyboard(settings.orders_enabled),
    )
    await callback.answer("Настройка сохранена.")


@router.message(F.text == "➕ Добавить товар")
async def add_product_start(message: Message, state: FSMContext) -> None:
    if not await is_admin_message(message):
        return
    await state.set_state(AddProductForm.name)
    await message.answer("Введите название товара:")


@router.message(AddProductForm.name)
async def add_product_name(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await state.set_state(AddProductForm.description)
    await message.answer("Введите описание товара:")


@router.message(AddProductForm.description)
async def add_product_description(message: Message, state: FSMContext) -> None:
    await state.update_data(description=message.text.strip())
    await state.set_state(AddProductForm.category)
    await message.answer("Введите категорию товара:")


@router.message(AddProductForm.category)
async def add_product_category(message: Message, state: FSMContext) -> None:
    await state.update_data(category=message.text.strip())
    await state.set_state(AddProductForm.price)
    await message.answer("Введите цену числом:")


@router.message(AddProductForm.price)
async def add_product_price(message: Message, state: FSMContext) -> None:
    try:
        price = float(message.text.replace(",", "."))
    except ValueError:
        await message.answer("Цена должна быть числом. Попробуйте ещё раз:")
        return
    await state.update_data(price=price)
    await state.set_state(AddProductForm.size)
    await message.answer("Введите размер или «-», если размера нет:")


@router.message(AddProductForm.size)
async def add_product_size(message: Message, state: FSMContext) -> None:
    size = None if message.text.strip() == "-" else message.text.strip()
    await state.update_data(size=size)
    await state.set_state(AddProductForm.stock_quantity)
    await message.answer("Введите количество на складе:")


@router.message(AddProductForm.stock_quantity)
async def add_product_stock(message: Message, state: FSMContext) -> None:
    if not message.text.isdigit():
        await message.answer("Количество должно быть целым числом. Попробуйте ещё раз:")
        return
    await state.update_data(stock_quantity=int(message.text))
    await state.set_state(AddProductForm.photo)
    await message.answer("Отправьте фото товара или напишите «-», чтобы пропустить:")


@router.message(AddProductForm.photo)
async def add_product_photo(message: Message, state: FSMContext) -> None:
    photo_file_id = None
    if message.photo:
        photo_file_id = message.photo[-1].file_id
    elif message.text and message.text.strip() != "-":
        await message.answer("Отправьте фото или напишите «-».")
        return

    data = await state.get_data()
    async with SessionLocal() as session:
        product = await queries.add_product(
            session=session,
            name=data["name"],
            description=data["description"],
            category_name=data["category"],
            price=data["price"],
            size=data.get("size"),
            stock_quantity=data["stock_quantity"],
            photo_file_id=photo_file_id,
        )
    await state.clear()
    await message.answer(f"Товар «{product.name}» добавлен.", reply_markup=admin_menu())


@router.message(F.text == "📋 Список товаров")
async def admin_products(message: Message) -> None:
    if not await is_admin_message(message):
        return
    async with SessionLocal() as session:
        products = await queries.list_active_products(session)
    if not products:
        await message.answer("Товаров пока нет.")
        return
    await message.answer("Список товаров:", reply_markup=admin_products_keyboard(products))


@router.callback_query(F.data.startswith("admin:product:"))
async def admin_product_detail(callback: CallbackQuery) -> None:
    if not await is_admin_callback(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    product_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        product = await queries.get_product(session, product_id)
    if not product:
        await callback.answer("Товар не найден.", show_alert=True)
        return
    await callback.message.answer(product_card(product), reply_markup=admin_product_actions(product.id))
    await callback.answer()


@router.callback_query(F.data.startswith("admin:price:"))
async def edit_price_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not await is_admin_callback(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    product_id = int(callback.data.split(":")[2])
    await state.update_data(product_id=product_id)
    await state.set_state(EditProductForm.price)
    await callback.message.answer("Введите новую цену:")
    await callback.answer()


@router.message(EditProductForm.price)
async def edit_price_save(message: Message, state: FSMContext) -> None:
    try:
        price = float(message.text.replace(",", "."))
    except ValueError:
        await message.answer("Цена должна быть числом.")
        return
    data = await state.get_data()
    async with SessionLocal() as session:
        await queries.update_product_price(session, data["product_id"], price)
    await state.clear()
    await message.answer("Цена обновлена.", reply_markup=admin_menu())


@router.callback_query(F.data.startswith("admin:stock:"))
async def edit_stock_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not await is_admin_callback(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    product_id = int(callback.data.split(":")[2])
    await state.update_data(product_id=product_id)
    await state.set_state(EditProductForm.stock)
    await callback.message.answer("Введите новый остаток:")
    await callback.answer()


@router.message(EditProductForm.stock)
async def edit_stock_save(message: Message, state: FSMContext) -> None:
    if not message.text.isdigit():
        await message.answer("Остаток должен быть целым числом.")
        return
    data = await state.get_data()
    async with SessionLocal() as session:
        await queries.update_product_stock(session, data["product_id"], int(message.text))
    await state.clear()
    await message.answer("Остаток обновлён.", reply_markup=admin_menu())


@router.callback_query(F.data.startswith("admin:delete:"))
async def admin_delete_product(callback: CallbackQuery) -> None:
    if not await is_admin_callback(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    product_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        await queries.deactivate_product(session, product_id)
    await callback.message.edit_text("Товар удалён из каталога.")
    await callback.answer()


@router.message(F.text == "📦 Заказы")
async def admin_orders(message: Message) -> None:
    if not await is_admin_message(message):
        return
    async with SessionLocal() as session:
        orders = await queries.list_orders(session)
    if not orders:
        await message.answer("Заказов пока нет.")
        return
    await message.answer("Последние заказы:", reply_markup=admin_orders_keyboard(orders))


@router.callback_query(F.data.startswith("admin:order:"))
async def admin_order_detail(callback: CallbackQuery) -> None:
    if not await is_admin_callback(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    order_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        order = await queries.get_order(session, order_id)
    if not order:
        await callback.answer("Заказ не найден.", show_alert=True)
        return
    await callback.message.answer(order_text(order), reply_markup=order_status_keyboard(order.id))
    await callback.answer()


@router.callback_query(F.data.startswith("admin:status:"))
async def admin_change_status(callback: CallbackQuery) -> None:
    if not await is_admin_callback(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    _, _, order_id_text, status = callback.data.split(":", 3)
    order_id = int(order_id_text)
    async with SessionLocal() as session:
        order = await queries.change_order_status(session, order_id, status)
    if not order:
        await callback.answer("Заказ не найден.", show_alert=True)
        return
    await callback.message.answer(f"Статус заказа №{order.id} изменён на: {status}.")
    try:
        await callback.bot.send_message(
            order.user.telegram_id,
            f"Статус вашего заказа №{order.id} изменён на: {status}.",
        )
    except Exception:
        pass
    await callback.answer()


@router.message(F.text == "📊 Статистика")
async def admin_stats(message: Message) -> None:
    if not await is_admin_message(message):
        return
    async with SessionLocal() as session:
        stats = await queries.get_admin_stats(session)
    await message.answer(
        "<b>📊 Статистика</b>\n\n"
        f"Заказов сегодня: {stats['orders_today']}\n"
        f"Продаж на сумму: {format_price(stats['sales_today'])}\n"
        f"Новых пользователей: {stats['new_users_today']}\n"
        f"Всего пользователей: {stats['total_users']}\n"
        f"Всего заказов: {stats['total_orders']}\n"
        f"Самый популярный товар: {stats['popular_product']}\n"
        f"Всего товаров: {stats['total_products']}",
    )
