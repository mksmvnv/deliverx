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
async def handle_update_command(message: Message, sheets_service: FromDishka[GoogleSheetsService]) -> None:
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
            main_categories = menu.get("main_categories", [])
            subcategories = menu.get("subcategories", [])
            items = menu.get("items", [])
            
            response = (
                f"✅ Меню успешно обновлено!\n\n"
                f"📊 Общая статистика:\n\n"
                f"  Основных разделов: *{len(main_categories)}*\n"
                f"  Подкатегорий: *{len(subcategories)}*\n"
                f"  Активных товаров: *{len(items)}*\n"
            )

            await message.answer(response)
    
        else:
            await message.answer("❌ Не удалось загрузить меню. Проверьте настройки или ссылку на таблицу.")

    except Exception as e:
        logger.error(f"Error updating menu: {e}")
        await message.answer(f"❌ Ошибка при обновлении меню.")


@router.message(Command("groupid"))
async def handle_groupid_command(message: Message) -> None:
    """Handle /groupid command to get chat ID of private group."""
    if not message.from_user:
        logger.info("This message is not from user.")
        return None

    if message.from_user.id not in settings.bot.admin_ids:
        return None

    if not message.chat:
        await message.answer("❌ Не удалось получить информацию о чате.")
        return None

    chat = message.chat

    # Log detailed info
    logger.info(f"Group info request - Chat ID: {chat.id}, Type: {chat.type}, Title: {chat.title}")

    # Prepare response message
    response = f"ID: `{chat.id}`\n"

    await message.answer(response)
