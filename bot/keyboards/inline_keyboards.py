from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.database.models import Category, Order, OrderStatus, Product


def categories_keyboard(categories: list[Category]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=category.name, callback_data=f"cat:{category.id}")] for category in categories]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def products_keyboard(products: list[Product], back_to_categories: bool = True) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=product.name, callback_data=f"product:{product.id}")] for product in products]
    if back_to_categories:
        rows.append([InlineKeyboardButton(text="⬅️ Назад к категориям", callback_data="catalog")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_keyboard(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🛒 Добавить в корзину", callback_data=f"cart:add:{product_id}")],
            [InlineKeyboardButton(text="⭐ Добавить в избранное", callback_data=f"fav:add:{product_id}")],
            [InlineKeyboardButton(text="⬅️ К каталогу", callback_data="catalog")],
        ]
    )


def cart_keyboard(items: list) -> InlineKeyboardMarkup:
    rows = []
    for item in items:
        rows.append(
            [
                InlineKeyboardButton(text="➖", callback_data=f"cart:dec:{item.product_id}"),
                InlineKeyboardButton(text=item.product.name[:25], callback_data=f"product:{item.product_id}"),
                InlineKeyboardButton(text="➕", callback_data=f"cart:inc:{item.product_id}"),
                InlineKeyboardButton(text="🗑", callback_data=f"cart:remove:{item.product_id}"),
            ]
        )
    rows.extend(
        [
            [InlineKeyboardButton(text="✅ Оформить заказ", callback_data="order:start")],
            [InlineKeyboardButton(text="🧹 Очистить корзину", callback_data="cart:clear")],
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def favorites_keyboard(products: list[Product]) -> InlineKeyboardMarkup:
    rows = []
    for product in products:
        rows.append(
            [
                InlineKeyboardButton(text=product.name[:25], callback_data=f"product:{product.id}"),
                InlineKeyboardButton(text="🛒", callback_data=f"cart:add:{product.id}"),
                InlineKeyboardButton(text="🗑", callback_data=f"fav:remove:{product.id}"),
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_order_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Оплата при получении", callback_data="order:pay:cash")],
            [InlineKeyboardButton(text="Тестовая онлайн-оплата", callback_data="order:pay:online")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data="order:cancel")],
        ]
    )


def admin_products_keyboard(products: list[Product]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=product.name, callback_data=f"admin:product:{product.id}")] for product in products]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_product_actions(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Изменить цену", callback_data=f"admin:price:{product_id}")],
            [InlineKeyboardButton(text="Изменить остаток", callback_data=f"admin:stock:{product_id}")],
            [InlineKeyboardButton(text="Удалить товар", callback_data=f"admin:delete:{product_id}")],
        ]
    )


def admin_orders_keyboard(orders: list[Order]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"№{order.id} • {order.status} • {int(order.total_price)} ₽", callback_data=f"admin:order:{order.id}")]
        for order in orders
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def order_status_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=status.value, callback_data=f"admin:status:{order_id}:{status.value}")]
            for status in OrderStatus
        ]
    )


def orders_toggle_keyboard(orders_enabled: bool) -> InlineKeyboardMarkup:
    text = "🔴 Выключить приём заказов" if orders_enabled else "🟢 Включить приём заказов"
    next_value = "off" if orders_enabled else "on"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data=f"admin:orders:{next_value}")]
        ]
    )
