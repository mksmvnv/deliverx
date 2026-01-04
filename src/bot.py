import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from dishka import make_async_container
from dishka.integrations.aiogram import AiogramProvider, setup_dishka

from src.core.config import settings
from src.core.providers import ServiceProvider
from src.handlers import admin, user
from src.services.google_sheets import GoogleSheetsService


async def main() -> None:
    """Configure and start bot."""
    # Configure logging
    logging.basicConfig(
        level=settings.logger.level,
        format=settings.logger.format,
        handlers=[
            logging.FileHandler(settings.logger.path),
            logging.StreamHandler(),
        ],
    )
    logger = logging.getLogger(__name__)

    # Initialize storage and dispatcher
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    dp.include_routers(user.router, admin.router)

    # Initialize bot
    bot = Bot(
        token=settings.bot.token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
    )

    # Create dependency injection container
    container = make_async_container(
        ServiceProvider(credentials_path=settings.google.credentials_path), AiogramProvider()
    )

    # Load menu on startup
    try:
        async with container() as request_container:
            sheets_service = await request_container.get(GoogleSheetsService)
            await sheets_service.connect()

            if settings.google.sheet_url:
                await sheets_service.fetch_menu(settings.google.sheet_url)
                main_categories_count = len(sheets_service.get_main_categories())
                items_count = len(sheets_service.menu_data.get("items", []))
                subcategories_count = len(sheets_service.menu_data.get("subcategories", []))
                logger.info(
                    f"Menu loaded successfully. "
                    f"Main categories: {main_categories_count}, "
                    f"Subcategories: {subcategories_count}, "
                    f"Items: {items_count}"
                )
            else:
                logger.warning("GOOGLE_SHEET_URL not set. Menu not loaded.")
    except Exception as e:
        logger.error(f"Failed to load menu on startup: {e}")

    # Setup DI integration
    setup_dishka(container=container, router=dp, auto_inject=True)

    # Start bot
    logger.info("Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
