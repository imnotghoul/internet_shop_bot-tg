from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import get_settings
from bot.database import queries
from bot.database.database import SessionLocal
from bot.handlers.common import cart_text, current_user, current_user_from_telegram, format_price, order_text
from bot.keyboards.inline_keyboards import confirm_order_keyboard
from bot.states.order_states import OrderForm, SearchForm


router = Router()


@router.message(F.text == "📦 Мои заказы")
async def my_orders(message: Message) -> None:
    async with SessionLocal() as session:
        user = await current_user(message, session)
        orders = await queries.list_user_orders(session, user)
    if not orders:
        await message.answer("У вас пока нет заказов.")
        return
    for order in orders[:10]:
        await message.answer(order_text(order))


@router.callback_query(F.data == "order:start")
async def start_order(callback: CallbackQuery, state: FSMContext) -> None:
    async with SessionLocal() as session:
        if not await queries.are_orders_enabled(session):
            await callback.answer("Магазин временно не принимает заказы.", show_alert=True)
            return
        user = await current_user_from_telegram(callback.from_user, session)
        items = await queries.get_cart_items(session, user)
    if not items:
        await callback.answer("Корзина пустая.", show_alert=True)
        return
    await state.set_state(OrderForm.customer_name)
    await callback.message.answer("Введите ваше имя:")
    await callback.answer()


@router.message(OrderForm.customer_name)
async def order_name(message: Message, state: FSMContext) -> None:
    await state.update_data(customer_name=message.text.strip())
    await state.set_state(OrderForm.phone)
    await message.answer("Введите телефон:")


@router.message(OrderForm.phone)
async def order_phone(message: Message, state: FSMContext) -> None:
    await state.update_data(phone=message.text.strip())
    await state.set_state(OrderForm.city)
    await message.answer("Введите город:")


@router.message(OrderForm.city)
async def order_city(message: Message, state: FSMContext) -> None:
    await state.update_data(city=message.text.strip())
    await state.set_state(OrderForm.address)
    await message.answer("Введите адрес доставки:")


@router.message(OrderForm.address)
async def order_address(message: Message, state: FSMContext) -> None:
    await state.update_data(address=message.text.strip())
    await state.set_state(OrderForm.comment)
    await message.answer("Введите комментарий к заказу или напишите «-», чтобы пропустить:")


@router.message(OrderForm.comment)
async def order_comment(message: Message, state: FSMContext) -> None:
    comment = None if message.text.strip() == "-" else message.text.strip()
    await state.update_data(comment=comment)
    await state.set_state(OrderForm.promo_code)
    await message.answer("Введите промокод или напишите «-», чтобы продолжить без скидки:")


@router.message(OrderForm.promo_code)
async def order_promo(message: Message, state: FSMContext) -> None:
    discount_percent = 0
    promo_text = message.text.strip()
    if promo_text != "-":
        async with SessionLocal() as session:
            promo = await queries.get_promo_code(session, promo_text)
        if promo:
            discount_percent = promo.discount_percent
            await message.answer(f"Промокод применён: скидка {discount_percent}%.")
        else:
            await message.answer("Промокод не найден. Продолжаем без скидки.")

    await state.update_data(discount_percent=discount_percent)
    await show_order_confirmation(message, state)


async def show_order_confirmation(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    async with SessionLocal() as session:
        user = await current_user(message, session)
        items = await queries.get_cart_items(session, user)
        total = queries.calculate_cart_total(items, data.get("discount_percent", 0))

    text = (
        f"{cart_text(items, total)}\n\n"
        f"<b>Данные доставки</b>\n"
        f"Имя: {data['customer_name']}\n"
        f"Телефон: {data['phone']}\n"
        f"Город: {data['city']}\n"
        f"Адрес: {data['address']}\n"
        f"Комментарий: {data.get('comment') or '-'}\n\n"
        "Выберите способ оплаты:"
    )
    await state.set_state(OrderForm.confirmation)
    await message.answer(text, reply_markup=confirm_order_keyboard())


@router.callback_query(OrderForm.confirmation, F.data.startswith("order:pay:"))
async def confirm_order(callback: CallbackQuery, state: FSMContext) -> None:
    payment_type = callback.data.split(":")[2]
    data = await state.get_data()
    if payment_type == "online":
        await callback.message.answer("Тестовая оплата прошла успешно.")

    async with SessionLocal() as session:
        user = await current_user_from_telegram(callback.from_user, session)
        try:
            order = await queries.create_order(
                session=session,
                user=user,
                customer_name=data["customer_name"],
                phone=data["phone"],
                city=data["city"],
                address=data["address"],
                comment=data.get("comment"),
                discount_percent=data.get("discount_percent", 0),
            )
        except ValueError as error:
            if str(error) == "orders_disabled":
                await callback.message.answer("Магазин временно не принимает заказы. Попробуйте позже.")
                await state.clear()
                await callback.answer()
                return
            await callback.answer(str(error), show_alert=True)
            return

    await callback.message.answer(f"Заказ №{order.id} создан. Сумма: {format_price(order.total_price)}")
    await notify_admins(callback.bot, order.id)
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "order:cancel")
async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.answer("Оформление заказа отменено.")
    await callback.answer()


async def notify_admins(bot, order_id: int) -> None:
    settings = get_settings()
    async with SessionLocal() as session:
        order = await queries.get_order(session, order_id)
    if not order:
        return
    username = f"@{order.user.username}" if order.user.username else "-"
    items_text = "\n".join(
        f"• {item.product_name} x {item.quantity} = {format_price(item.price * item.quantity)}"
        for item in order.items
    )
    text = (
        f"📦 <b>Новый заказ №{order.id}</b>\n\n"
        f"Сумма: <b>{format_price(order.total_price)}</b>\n"
        f"Статус: {order.status}\n\n"
        f"<b>Товары</b>\n{items_text}\n\n"
        f"<b>Клиент</b>\n"
        f"Имя: {order.customer_name}\n"
        f"Телефон: {order.phone}\n"
        f"Город: {order.city}\n"
        f"Адрес: {order.address}\n"
        f"Комментарий: {order.comment or '-'}\n"
        f"Telegram ID: {order.user.telegram_id}\n"
        f"Username: {username}"
    )
    for admin_id in settings.admins:
        try:
            await bot.send_message(admin_id, text)
        except Exception:
            pass


@router.message(F.text == "🔎 Поиск")
async def search_start(message: Message, state: FSMContext) -> None:
    await state.set_state(SearchForm.query)
    await message.answer("Введите название товара:")


@router.message(SearchForm.query)
async def search_query(message: Message, state: FSMContext) -> None:
    async with SessionLocal() as session:
        products = await queries.search_products(session, message.text)
    await state.clear()
    if not products:
        await message.answer("Товары не найдены.")
        return
    from bot.keyboards.inline_keyboards import products_keyboard

    await message.answer("Найденные товары:", reply_markup=products_keyboard(products, back_to_categories=False))
