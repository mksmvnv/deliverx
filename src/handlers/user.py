import logging
import re
from datetime import datetime

import phonenumbers
from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InaccessibleMessage, Message
from dishka.integrations.aiogram import FromDishka, inject
from phonenumbers import NumberParseException

from src.core.config import settings
from src.keyboards.inline import (
    get_cart_keyboard,
    get_categories_keyboard,
    get_items_keyboard,
    get_quantity_keyboard,
)
from src.keyboards.reply import get_phone_keyboard
from src.services.cart import CartService
from src.services.google_sheets import GoogleSheetsService
from src.states.order import OrderStates

router = Router()
cart_service = CartService()

logger = logging.getLogger(__name__)


@router.message(CommandStart())
@inject
async def handle_start_command(
    message: Message,
    state: FSMContext,
    sheets_service: FromDishka[GoogleSheetsService],
) -> None:
    """Handle /start command."""
    await state.clear()

    if not message.from_user:
        logger.info("Message is not from user.")
        return None

    # Check if menu is loaded
    if not sheets_service.menu_data:
        await message.answer("❌ Меню временно недоступно. \n\nПопробуйте позже.")
        return None

    # Save user's full name
    full_name = message.from_user.full_name
    await state.update_data(full_name=full_name)

    await message.answer(
        f"👋 Привет, *{full_name}*!\n\n"
        "Укажите дату и время бронирования в формате:\nДД.ММ.ГГГГ ЧЧ:ММ\n\n"
        "Например: `01.01.2026 19:30`"
    )
    await state.set_state(OrderStates.waiting_for_date)


@router.message(OrderStates.waiting_for_date)
@inject
async def handle_date(message: Message, state: FSMContext) -> None:
    """Handle date input."""
    if not message.text:
        logger.info("Message has no text.")
        return None

    date_str = message.text.strip()

    # Simple date format validation
    date_pattern = r"^\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}$"
    if not re.match(date_pattern, date_str):
        await message.answer(
            "❌ Неверный формат даты.\n\nПожалуйста, используйте формат: ДД.ММ.ГГГГ ЧЧ:ММ\n"
            "Например: `25.12.2024 19:30`\n\n"
            "Попробуйте еще раз:"
        )
        return None

    try:
        # Parse and validate date
        booking_date = datetime.strptime(date_str, "%d.%m.%Y %H:%M")

        # Check if date is in the past
        if booking_date < datetime.now():
            await message.answer("❌ Дата не может быть в прошлом.\n\nУкажите будущую дату:")
            return None

    except ValueError:
        await message.answer("❌ Некорректная дата.\n\nПожалуйста, проверьте и введите снова:")
        return None

    # Save booking date
    await state.update_data(booking_date=date_str)

    # Request phone number
    await message.answer(
        "📱 Введите ваш номер телефона или нажмите кнопку ниже:",
        reply_markup=get_phone_keyboard(),
    )
    await state.set_state(OrderStates.waiting_for_phone)


@router.message(OrderStates.waiting_for_phone)
@inject
async def handle_phone(
    message: Message, state: FSMContext, sheets_service: FromDishka[GoogleSheetsService]
) -> None:
    """Handle phone number input."""
    phone = None

    # If user shared contact
    if message.contact and message.contact.phone_number:
        phone = message.contact.phone_number
    # If user sent text
    elif message.text:
        phone = message.text.strip()
    else:
        await message.answer("📱 Пожалуйста, отправьте номер телефона или нажмите кнопку ниже:")
        return None

    # Validate phone number
    if not phone:
        await message.answer("❌ Не удалось получить номер телефона.\n\nПопробуйте еще раз:")
        return None

    try:
        # Parse phone number
        parsed = phonenumbers.parse(phone, "RU")  # Russia as default region

        # Check if number is valid
        if not phonenumbers.is_valid_number(parsed):
            await message.answer(
                "❌ Некорректный номер телефона.\n\n"
                "Пожалуйста, введите номер в формате:\n"
                "+7.......... или 8..........\n\n"
                "Например: `+79991234567` или `89991234567`"
            )
            return None

        # Format to E164 standard (+79991234567)
        formatted_phone = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)

    except NumberParseException:
        await message.answer(
            "❌ Некорректный номер телефона.\n\n"
            "Пожалуйста, введите номер в формате:\n"
            "+7.......... или 8..........\n\n"
            "Например: `+79991234567` или `89991234567`"
        )
        return None

    # Save phone number
    await state.update_data(phone_number=formatted_phone)

    # Continue with menu
    categories = sheets_service.get_categories()
    if not categories:
        await message.answer("❌ Категории временно недоступны.")
        return None

    await message.answer("📂 Выберите категорию:", reply_markup=get_categories_keyboard(categories))
    await state.set_state(OrderStates.selecting_category)


@router.callback_query(F.data.startswith("cat_page_"))
@inject
async def handle_category_pagination(
    callback: CallbackQuery, sheets_service: FromDishka[GoogleSheetsService]
) -> None:
    """Handle category pagination."""
    if not callback.data:
        logger.info("Callback has no data.")
        return None

    if not callback.message or isinstance(callback.message, InaccessibleMessage):
        logger.info("Message is inaccessible.")
        return None

    page = int(callback.data.split("_")[2])
    categories = sheets_service.get_categories()

    await callback.message.edit_reply_markup(reply_markup=get_categories_keyboard(categories, page))
    await callback.answer()


@router.callback_query(F.data.startswith("category_"))
@inject
async def handle_category_selection(
    callback: CallbackQuery,
    state: FSMContext,
    sheets_service: FromDishka[GoogleSheetsService],
) -> None:
    """Handle category selection."""
    if not callback.data:
        logger.info("Callback has no data.")
        return None

    if not callback.message or isinstance(callback.message, InaccessibleMessage):
        logger.info("Message is inaccessible.")
        return None

    category = callback.data.split("_", 1)[1]
    items = sheets_service.get_items_by_category(category)

    if not items:
        await callback.answer("❌ В этой категории пока нет доступных позиций", show_alert=True)
        return None

    await callback.message.edit_text(
        f"📂 Категория: *{category}*\n\nВыберите блюдо:",
        reply_markup=get_items_keyboard(items, category),
    )
    await state.set_state(OrderStates.selecting_items)
    await callback.answer()


@router.callback_query(F.data.startswith("item_page_"))
@inject
async def handle_item_pagination(
    callback: CallbackQuery, sheets_service: FromDishka[GoogleSheetsService]
) -> None:
    """Handle item pagination."""
    if not callback.data:
        logger.info("Callback has no data.")
        return None

    if not callback.message or isinstance(callback.message, InaccessibleMessage):
        logger.info("Message is inaccessible.")
        return None

    _, _, category, page_str = callback.data.split("_")
    page = int(page_str)
    items = sheets_service.get_items_by_category(category)

    await callback.message.edit_reply_markup(reply_markup=get_items_keyboard(items, category, page))
    await callback.answer()


@router.callback_query(F.data.startswith("item_"))
@inject
async def handle_item_selection(
    callback: CallbackQuery, sheets_service: FromDishka[GoogleSheetsService]
) -> None:
    """Handle item selection."""
    if not callback.data:
        logger.info("Callback has no data.")
        return None

    if not callback.message:
        logger.info("Callback has no message.")
        return None

    sku = callback.data.split("_")[1]
    item = sheets_service.get_item_by_sku(sku)

    if not item:
        await callback.answer("❌ Товар не найден", show_alert=True)
        return None

    await callback.message.answer(
        f"✅ Вы выбрали: *{item['item']}*\n\nЦена: *{item['price']} ₽*\n\nВыберите количество:",
        reply_markup=get_quantity_keyboard(sku),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("add_"))
@inject
async def handle_add_to_cart(
    callback: CallbackQuery, sheets_service: FromDishka[GoogleSheetsService]
) -> None:
    """Handle adding item to cart."""
    if not callback.data:
        logger.info("Callback has no data.")
        return None

    if not callback.message or isinstance(callback.message, InaccessibleMessage):
        logger.info("Message is inaccessible.")
        return None

    _, sku, quantity_str = callback.data.split("_")
    quantity = int(quantity_str)

    item = sheets_service.get_item_by_sku(sku)
    if not item:
        await callback.answer("❌ Товар не найден", show_alert=True)
        return None

    user_id = callback.from_user.id
    cart_service.add_to_cart(user_id, item, quantity)

    await callback.message.delete()
    await callback.message.answer(f"✅ Добавлено *{item['item']}* x *{quantity}* шт. в корзину")
    await callback.answer()


@router.callback_query(F.data == "view_cart")
async def view_cart(callback: CallbackQuery) -> None:
    """Display user's cart."""
    if not callback.data:
        logger.info("Callback has no data.")
        return None

    if not callback.message:
        logger.info("Callback has no message.")
        return None

    user_id = callback.from_user.id
    cart_summary = cart_service.get_cart_summary(user_id)

    if "Корзина пуста" in cart_summary:
        await callback.answer(cart_summary, show_alert=True)
        return None

    await callback.message.answer(cart_summary, reply_markup=get_cart_keyboard())
    await callback.answer()


@router.callback_query(F.data == "back_to_categories")
@inject
async def back_to_categories(
    callback: CallbackQuery, sheets_service: FromDishka[GoogleSheetsService]
) -> None:
    """Return to categories menu."""
    if not callback.message or isinstance(callback.message, InaccessibleMessage):
        logger.info("Message is inaccessible.")
        return None

    categories = sheets_service.get_categories()
    await callback.message.edit_text(
        "📂 Выберите категорию:", reply_markup=get_categories_keyboard(categories)
    )
    await callback.answer()


@router.callback_query(F.data == "clear_cart")
@inject
async def clear_cart(
    callback: CallbackQuery, sheets_service: FromDishka[GoogleSheetsService]
) -> None:
    """Clear user's cart."""
    if not callback.message or isinstance(callback.message, InaccessibleMessage):
        logger.info("Message is inaccessible.")
        return None

    user_id = callback.from_user.id
    cart_service.clear_cart(user_id)

    # Show empty cart message with return button
    await callback.message.edit_text(
        "🛒 Корзина очищена\n\nВыберите категорию:",
        reply_markup=get_categories_keyboard(sheets_service.get_categories()),
    )
    await callback.answer("🛒 Корзина очищена")


@router.callback_query(F.data == "cancel_add")
async def handle_cancel_add(callback: CallbackQuery) -> None:
    """Handle cancellation of adding item to cart."""
    if not callback.message or isinstance(callback.message, InaccessibleMessage):
        logger.info("Message is inaccessible.")
        return None

    try:
        # Delete quantity selection message
        await callback.message.delete()
        await callback.answer()

    except Exception as e:
        await callback.answer("❌")
        logger.error(f"Error in cancel_add: {e}")


@router.callback_query(F.data == "confirm_order")
@inject
async def confirm_order(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    sheets_service: FromDishka[GoogleSheetsService],
) -> None:
    """Confirm and send order."""
    if not callback.from_user:
        logger.info("Callback is not from user.")
        return None

    if not callback.message or isinstance(callback.message, InaccessibleMessage):
        logger.info("Message is inaccessible.")
        return None

    user_id = callback.from_user.id
    user_data = await state.get_data()

    # Validate required data
    required_fields = {
        'full_name': user_data.get('full_name'),
        'phone_number': user_data.get('phone_number'),
        'booking_date': user_data.get('booking_date'),
    }
    
    # Check for missing data
    missing_fields = []
    for field_name, field_value in required_fields.items():
        if field_value is None:
            missing_fields.append(field_name)
    
    if missing_fields:
        error_message = (
            "❌ Заказ аннулирован!\n\n"
            "Отсутствуют необходимые данные.\n\n"
            "Пожалуйста, нажмите /start чтобы начать бронирование сначала."
        )
        await callback.message.answer(error_message)
        await callback.answer()
        return None

    # Get cart data
    cart = cart_service.get_cart(user_id)
    if not cart:
        await callback.answer("🛒 Корзина пуста", show_alert=True)
        return None

    # Calculate total amount
    total_amount = 0
    for item_data in cart.values():
        total_amount += item_data["price"] * item_data["quantity"]

    # Format order message
    order_message = (
        "📋 *Новый заказ!*\n\n"
        f"👤 *Имя:* {user_data['full_name']}\n"
        f"📞 *Телефон:* {user_data['phone_number']}\n"
        f"📅 *Дата бронирования:* {user_data['booking_date']}\n\n"
        "*Заказ:*\n\n"
    )

    # Add items to message
    for i, (sku, item_data) in enumerate(cart.items(), 1):
        item_total = item_data["price"] * item_data["quantity"]
        order_message += (
            f"{i}. *{item_data['item']}*\n"
            f"   Артикул: {sku}\n"
            f"   Категория: {item_data['category']}\n"
            f"   Цена: *{item_data['price']} ₽* × *{item_data['quantity']}* = *{item_total} ₽*\n\n"
        )

    # Add total amount
    order_message += f"💰 *Итого к оплате: {total_amount} ₽*"

    # Send order to admin chats
    try:
        for chat_id in settings.bot.chat_ids:
            await bot.send_message(chat_id=chat_id, text=order_message)

        # Clear user's cart
        cart_service.clear_cart(user_id)

        # Notify user
        await callback.message.answer(
            f"👍 Заказ подтвержден и отправлен!\n\n"
            f"Сумма заказа: *{total_amount} ₽*\n\n"
            f"С вами свяжутся для уточнения деталей.",
        )

        # Return to categories
        categories = sheets_service.get_categories()
        await callback.message.answer(
            "📂 Выберите категорию для нового заказа:",
            reply_markup=get_categories_keyboard(categories),
        )

    except Exception as e:
        logger.error(f"Error sending order: {e}")
        await callback.message.answer(f"❌ Ошибка при отправке заказа: {str(e)}")

    await callback.answer()
