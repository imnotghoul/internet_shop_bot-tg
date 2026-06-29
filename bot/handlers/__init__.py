from aiogram import Router

from bot.handlers import admin, cart, catalog, favorites, orders, user


def setup_routers() -> Router:
    router = Router()
    router.include_router(user.router)
    router.include_router(catalog.router)
    router.include_router(cart.router)
    router.include_router(favorites.router)
    router.include_router(orders.router)
    router.include_router(admin.router)
    return router
