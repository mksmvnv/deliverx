import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from dishka.integrations.aiogram import FromDishka, inject

from src.core.config import settings
from src.services.google_sheets import GoogleSheetsService

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("update"))
@inject
async def handle_update_command(
    message: Message, sheets_service: FromDishka[GoogleSheetsService]
) -> None:
    """Handle /update command."""
    if not message.from_user:
        logger.info("This message is not from user.")
        return None

    if message.from_user.id not in settings.bot.admin_ids:
        return None

    try:
        await message.answer("🔄 Обновление меню...")

        # Connect to Google Sheets menu
        if not sheets_service.client:
            await sheets_service.connect()

        # Update menu
        menu = await sheets_service.fetch_menu(settings.google.sheet_url)

        if menu and menu.get("items"):
            categories_count = len(menu.get("categories", []))
            items_count = len(menu.get("items", []))

            await message.answer(
                f"✅ Меню успешно обновлено!\n"
                f"📂 Категорий: {categories_count}\n"
                f"🍽️ Позиций: {items_count}"
            )
        else:
            await message.answer("❌ Не удалось загрузить меню. Проверьте настройки.")

    except Exception as e:
        logger.error(f"Error updating menu: {e}")
        await message.answer(f"❌ Ошибка при обновлении меню: {str(e)}")
