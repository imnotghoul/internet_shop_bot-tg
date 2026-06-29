from decimal import Decimal

from aiogram.types import Message, User as TelegramUser
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import get_settings
from bot.database.models import CartItem, Order, Product, User
from bot.database.queries import get_or_create_user


async def current_user(message: Message, session: AsyncSession) -> User:
    return await current_user_from_telegram(message.from_user, session)


async def current_user_from_telegram(telegram_user: TelegramUser, session: AsyncSession) -> User:
    settings = get_settings()
    return await get_or_create_user(
        session=session,
        telegram_id=telegram_user.id,
        username=telegram_user.username,
        first_name=telegram_user.first_name,
        admin_ids=settings.admins,
    )


def format_price(value: Decimal | float | int) -> str:
    return f"{int(value):,}".replace(",", " ") + " ₽"


def product_card(product: Product) -> str:
    size = f"\nРазмер: {product.size}" if product.size else ""
    return (
        f"<b>{product.name}</b>\n\n"
        f"{product.description}\n\n"
        f"Категория: {product.category.name}\n"
        f"Цена: {format_price(product.price)}{size}\n"
        f"На складе: {product.stock_quantity}"
    )


def cart_text(items: list[CartItem], total: Decimal) -> str:
    lines = ["<b>🛒 Корзина</b>\n"]
    for item in items:
        line_total = Decimal(str(item.product.price)) * item.quantity
        lines.append(
            f"• {item.product.name} x {item.quantity} = {format_price(line_total)}"
        )
    lines.append(f"\nИтого: <b>{format_price(total)}</b>")
    return "\n".join(lines)


def order_text(order: Order) -> str:
    items = "\n".join(
        f"• {item.product_name} x {item.quantity} = {format_price(Decimal(str(item.price)) * item.quantity)}"
        for item in order.items
    )
    return (
        f"<b>Заказ №{order.id}</b>\n"
        f"Дата: {order.created_at:%d.%m.%Y %H:%M}\n"
        f"Статус: {order.status}\n"
        f"Сумма: {format_price(order.total_price)}\n\n"
        f"{items}"
    )
