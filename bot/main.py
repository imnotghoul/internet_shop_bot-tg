import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot.config import get_settings
from bot.database.database import SessionLocal, create_db
from bot.database.seed import seed_data
from bot.handlers import setup_routers


async def on_startup() -> None:
    await create_db()
    async with SessionLocal() as session:
        await seed_data(session)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = get_settings()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()
    dispatcher.include_router(setup_routers())

    await on_startup()
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
