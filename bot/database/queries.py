from datetime import datetime, time
from decimal import Decimal

from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.database.models import CartItem, Category, Favorite, Order, OrderItem, Product, PromoCode, ShopSettings, User


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: str | None,
    first_name: str | None,
    admin_ids: set[int],
) -> User:
    user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
    if user:
        user.username = username
        user.first_name = first_name
        user.is_admin = telegram_id in admin_ids
        await session.commit()
        return user

    user = User(
        telegram_id=telegram_id,
        username=username,
        first_name=first_name,
        is_admin=telegram_id in admin_ids,
    )
    session.add(user)
    await session.commit()
    return user


async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User | None:
    return await session.scalar(select(User).where(User.telegram_id == telegram_id))


async def list_categories(session: AsyncSession) -> list[Category]:
    return list((await session.scalars(select(Category).order_by(Category.name))).all())


async def get_or_create_category(session: AsyncSession, name: str) -> Category:
    name = name.strip()
    category = await session.scalar(select(Category).where(func.lower(Category.name) == name.lower()))
    if category:
        return category
    category = Category(name=name)
    session.add(category)
    await session.flush()
    return category


async def list_products_by_category(session: AsyncSession, category_id: int) -> list[Product]:
    result = await session.scalars(
        select(Product)
        .where(Product.category_id == category_id, Product.is_active.is_(True))
        .order_by(Product.name)
    )
    return list(result.all())


async def list_active_products(session: AsyncSession) -> list[Product]:
    result = await session.scalars(
        select(Product)
        .options(selectinload(Product.category))
        .where(Product.is_active.is_(True))
        .order_by(Product.name)
    )
    return list(result.all())


async def get_product(session: AsyncSession, product_id: int) -> Product | None:
    return await session.scalar(
        select(Product)
        .options(selectinload(Product.category))
        .where(Product.id == product_id, Product.is_active.is_(True))
    )


async def search_products(session: AsyncSession, query: str) -> list[Product]:
    result = await session.scalars(
        select(Product)
        .where(Product.is_active.is_(True), Product.name.ilike(f"%{query.strip()}%"))
        .order_by(Product.name)
    )
    return list(result.all())


async def add_product(
    session: AsyncSession,
    name: str,
    description: str,
    category_name: str,
    price: float,
    size: str | None,
    stock_quantity: int,
    photo_file_id: str | None,
) -> Product:
    category = await get_or_create_category(session, category_name)
    product = Product(
        category=category,
        name=name,
        description=description,
        price=price,
        size=size,
        stock_quantity=stock_quantity,
        photo_file_id=photo_file_id,
    )
    session.add(product)
    await session.commit()
    return product


async def update_product_price(session: AsyncSession, product_id: int, price: float) -> None:
    product = await session.get(Product, product_id)
    if product:
        product.price = price
        await session.commit()


async def update_product_stock(session: AsyncSession, product_id: int, stock: int) -> None:
    product = await session.get(Product, product_id)
    if product:
        product.stock_quantity = stock
        await session.commit()


async def deactivate_product(session: AsyncSession, product_id: int) -> None:
    product = await session.get(Product, product_id)
    if product:
        product.is_active = False
        await session.commit()


async def add_to_cart(session: AsyncSession, user: User, product_id: int) -> tuple[bool, str]:
    product = await get_product(session, product_id)
    if not product or product.stock_quantity <= 0:
        return False, "Товара нет в наличии."

    cart_item = await session.scalar(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )
    if cart_item:
        if cart_item.quantity + 1 > product.stock_quantity:
            return False, "На складе нет такого количества товара."
        cart_item.quantity += 1
    else:
        cart_item = CartItem(user_id=user.id, product_id=product_id, quantity=1)
        session.add(cart_item)
    await session.commit()
    return True, "Товар добавлен в корзину."


async def get_cart_items(session: AsyncSession, user: User) -> list[CartItem]:
    result = await session.scalars(
        select(CartItem)
        .options(selectinload(CartItem.product).selectinload(Product.category))
        .where(CartItem.user_id == user.id)
        .order_by(CartItem.id)
    )
    return list(result.all())


def calculate_cart_total(items: list[CartItem], discount_percent: int = 0) -> Decimal:
    total = sum(Decimal(str(item.product.price)) * item.quantity for item in items)
    if discount_percent:
        total = total * Decimal(100 - discount_percent) / Decimal(100)
    return total.quantize(Decimal("0.01"))


async def change_cart_quantity(session: AsyncSession, user: User, product_id: int, delta: int) -> tuple[bool, str]:
    item = await session.scalar(
        select(CartItem)
        .options(selectinload(CartItem.product))
        .where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )
    if not item:
        return False, "Товар не найден в корзине."

    new_quantity = item.quantity + delta
    if new_quantity <= 0:
        await session.delete(item)
        await session.commit()
        return True, "Товар удалён из корзины."
    if new_quantity > item.product.stock_quantity:
        return False, "На складе нет такого количества товара."
    item.quantity = new_quantity
    await session.commit()
    return True, "Количество обновлено."


async def remove_from_cart(session: AsyncSession, user: User, product_id: int) -> None:
    item = await session.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id))
    if item:
        await session.delete(item)
        await session.commit()


async def clear_cart(session: AsyncSession, user: User) -> None:
    for item in await get_cart_items(session, user):
        await session.delete(item)
    await session.commit()


async def add_to_favorites(session: AsyncSession, user: User, product_id: int) -> bool:
    exists = await session.scalar(select(Favorite).where(Favorite.user_id == user.id, Favorite.product_id == product_id))
    if exists:
        return False
    session.add(Favorite(user_id=user.id, product_id=product_id))
    await session.commit()
    return True


async def remove_from_favorites(session: AsyncSession, user: User, product_id: int) -> None:
    favorite = await session.scalar(select(Favorite).where(Favorite.user_id == user.id, Favorite.product_id == product_id))
    if favorite:
        await session.delete(favorite)
        await session.commit()


async def list_favorites(session: AsyncSession, user: User) -> list[Product]:
    result = await session.scalars(
        select(Product)
        .join(Favorite, Favorite.product_id == Product.id)
        .where(Favorite.user_id == user.id, Product.is_active.is_(True))
        .order_by(Product.name)
    )
    return list(result.all())


async def get_promo_code(session: AsyncSession, code: str) -> PromoCode | None:
    return await session.scalar(
        select(PromoCode).where(func.upper(PromoCode.code) == code.strip().upper(), PromoCode.is_active.is_(True))
    )


async def get_shop_settings(session: AsyncSession) -> ShopSettings:
    settings = await session.scalar(select(ShopSettings).where(ShopSettings.id == 1))
    if settings:
        return settings
    settings = ShopSettings(id=1, orders_enabled=True)
    session.add(settings)
    await session.commit()
    return settings


async def are_orders_enabled(session: AsyncSession) -> bool:
    settings = await get_shop_settings(session)
    return settings.orders_enabled


async def set_orders_enabled(session: AsyncSession, enabled: bool) -> ShopSettings:
    settings = await get_shop_settings(session)
    settings.orders_enabled = enabled
    await session.commit()
    return settings


async def create_order(
    session: AsyncSession,
    user: User,
    customer_name: str,
    phone: str,
    city: str,
    address: str,
    comment: str | None,
    discount_percent: int = 0,
) -> Order:
    if not await are_orders_enabled(session):
        raise ValueError("orders_disabled")

    items = await get_cart_items(session, user)
    if not items:
        raise ValueError("cart_empty")

    for item in items:
        if item.quantity > item.product.stock_quantity:
            raise ValueError(f"not_enough_stock:{item.product.name}")

    total = calculate_cart_total(items, discount_percent)
    order = Order(
        user_id=user.id,
        customer_name=customer_name,
        phone=phone,
        city=city,
        address=address,
        comment=comment,
        total_price=total,
    )
    session.add(order)
    await session.flush()

    for item in items:
        item.product.stock_quantity -= item.quantity
        session.add(
            OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                product_name=item.product.name,
                quantity=item.quantity,
                price=item.product.price,
            )
        )
        await session.delete(item)

    await session.commit()
    return await get_order(session, order.id) or order


async def get_order(session: AsyncSession, order_id: int) -> Order | None:
    return await session.scalar(
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.user))
        .where(Order.id == order_id)
    )


async def list_user_orders(session: AsyncSession, user: User) -> list[Order]:
    result = await session.scalars(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.user_id == user.id)
        .order_by(desc(Order.created_at))
    )
    return list(result.all())


async def list_orders(session: AsyncSession, only_new: bool = False) -> list[Order]:
    conditions = []
    if only_new:
        conditions.append(Order.status == "Новый")
    result = await session.scalars(
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.user))
        .where(and_(*conditions))
        .order_by(desc(Order.created_at))
        .limit(30)
    )
    return list(result.all())


async def change_order_status(session: AsyncSession, order_id: int, status: str) -> Order | None:
    order = await get_order(session, order_id)
    if order:
        order.status = status
        await session.commit()
    return order


async def get_admin_stats(session: AsyncSession) -> dict[str, object]:
    today_start = datetime.combine(datetime.utcnow().date(), time.min)
    today_orders = await session.scalars(select(Order).where(Order.created_at >= today_start))
    today_orders_list = list(today_orders.all())

    total_users = await session.scalar(select(func.count(User.id)))
    total_orders = await session.scalar(select(func.count(Order.id)))
    total_products = await session.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True)))
    new_users_today = await session.scalar(select(func.count(User.id)).where(User.created_at >= today_start))

    popular_row = (
        await session.execute(
            select(OrderItem.product_name, func.sum(OrderItem.quantity).label("qty"))
            .group_by(OrderItem.product_name)
            .order_by(desc("qty"))
            .limit(1)
        )
    ).first()

    return {
        "orders_today": len(today_orders_list),
        "sales_today": sum(Decimal(str(order.total_price)) for order in today_orders_list),
        "new_users_today": new_users_today or 0,
        "total_users": total_users or 0,
        "total_orders": total_orders or 0,
        "total_products": total_products or 0,
        "popular_product": popular_row[0] if popular_row else "Пока нет продаж",
    }
