from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import Category, Product, PromoCode, ShopSettings


async def seed_data(session: AsyncSession) -> None:
    settings = await session.get(ShopSettings, 1)
    if not settings:
        session.add(ShopSettings(id=1, orders_enabled=True))
        await session.flush()

    categories_count = await session.scalar(select(func.count(Category.id)))
    if categories_count:
        await session.commit()
        return

    category_names = ["Кроссовки", "Худи", "Футболки", "Аксессуары"]
    categories = {name: Category(name=name) for name in category_names}
    session.add_all(categories.values())
    await session.flush()

    session.add_all(
        [
            Product(
                category=categories["Кроссовки"],
                name="Nike Air Max",
                description="Удобные кроссовки для города и прогулок.",
                price=12990,
                size="42",
                stock_quantity=5,
            ),
            Product(
                category=categories["Худи"],
                name="Hoodie Black",
                description="Чёрное базовое худи из плотного хлопка.",
                price=4990,
                size="L",
                stock_quantity=10,
            ),
            Product(
                category=categories["Футболки"],
                name="T-Shirt White",
                description="Белая футболка свободного кроя.",
                price=1990,
                size="M",
                stock_quantity=20,
            ),
            Product(
                category=categories["Аксессуары"],
                name="Cap Basic",
                description="Базовая кепка на каждый день.",
                price=1490,
                size="one size",
                stock_quantity=15,
            ),
            PromoCode(code="SALE10", discount_percent=10, is_active=True),
        ]
    )
    await session.commit()
