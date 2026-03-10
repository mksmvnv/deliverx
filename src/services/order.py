import logging
import re
from datetime import datetime

import phonenumbers
from aiogram import Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, InaccessibleMessage, Message
from phonenumbers import NumberParseException

from src.core.config import settings
from src.keyboards.inline import (
    get_cart_keyboard,
    get_items_keyboard,
    get_main_categories_keyboard,
    get_quantity_keyboard,
    get_subcategories_keyboard,
)
from src.keyboards.reply import get_new_order_keyboard, get_phone_keyboard
from src.services import CartService, GoogleSheetsService
from src.states.order import OrderStates

logger = logging.getLogger(__name__)


class OrderService:
    """Service for handling order-related business logic."""

    def __init__(
        self,
        sheets_service: GoogleSheetsService,
        cart_service: CartService,
        bot: Bot | None = None,
    ):
        self.sheets_service = sheets_service
        self.cart_service = cart_service
        self.bot = bot

    async def process_start_order(
        self,
        message: Message,
        state: FSMContext,
    ) -> None:
        """Common processing logic for starting new order."""
        await state.clear()

        if not message.from_user:
            logger.info("Message is not from user.")
            return None

        # Check if menu is loaded
        if not self.sheets_service.menu_data:
            await message.answer("❌ Меню временно недоступно. \n\nПопробуйте позже.")
            return None

        full_name = message.from_user.full_name
        photo_path = str(settings.bot.welcome_photo_path)

        with open(photo_path, "rb") as f:
            photo_bytes = f.read()

        photo = BufferedInputFile(file=photo_bytes, filename="welcome.jpg")

        await message.answer_photo(
            photo=photo,
            caption=(
                f"👋 Привет, *{full_name}*!\n\nПожалуйста, укажите дату и время бронирования.\n\n"
                "Например: `01.01.2026 20:30`"
            ),
            reply_markup=get_new_order_keyboard(),
        )
        await state.set_state(OrderStates.waiting_for_date)

    async def process_date_input(
        self,
        message: Message,
        state: FSMContext,
    ) -> None:
        """Handle date+time input."""
        if not message.text:
            logger.info("Message has no text.")
            return None

        dt_str = message.text.strip()

        dt_pattern = r"^\d{2}\.\d{2}\.\d{4}\s+\d{2}:\d{2}$"
        if not re.match(dt_pattern, dt_str):
            await message.answer("❌ Неверный формат.\n\nВведите в формате: `ДД.ММ.ГГГГ ЧЧ:ММ`")
            return None

        try:
            # Parse and validate datetime
            booking_dt = datetime.strptime(dt_str, "%d.%m.%Y %H:%M")
            current_dt = datetime.now()

            # Check if datetime is in the past
            if booking_dt < current_dt:
                await message.answer("❌ Дата/время не может быть в прошлом.\n\nУкажите текущее или будущее время:")
                return None

        except ValueError:
            await message.answer("❌ Некорректная дата/время.\n\nПожалуйста, проверьте и введите снова:")
            return None

        # Save booking datetime
        await state.update_data(booking_date=dt_str)

        await message.answer("✅ Дата и время сохранены!")

        await message.answer(
            "✍️ Напишите Фамилию и Имя, на которые был куплен билет на мероприятие.\n\nНапример: `Иванов Иван`",
        )
        await state.set_state(OrderStates.waiting_for_ticket_name)

    async def process_ticket_name_input(
        self,
        message: Message,
        state: FSMContext,
    ) -> None:
        """Handle ticket holder's full name input."""
        if not message.text:
            await message.answer("❌ Пожалуйста, введите Фамилию и Имя:")
            return None

        full_name = message.text.strip()

        # Basic validation: should contain at least 3 words
        if len(full_name.split()) != 2:
            await message.answer("❌ Пожалуйста, введите Фамилию и Имя.\n\nНапример: `Иванов Иван`")
            return None

        # Check for valid characters (Cyrillic letters, spaces, hyphens)
        if not re.match(r"^[А-Яа-яЁё\s\-]+$", full_name):
            await message.answer(
                "❌ Фамилия и Имя должны содержать только русские буквы, пробелы и дефисы.\n\nПожалуйста, введите снова:"
            )
            return None

        # Save ticket holder's name
        await state.update_data(full_name=full_name)

        # Notify
        await message.answer("✅ Фамилия и Имя сохранены!")

        # Continue to phone number request
        await message.answer(
            "📱 Теперь введите ваш номер телефона или нажмите кнопку ниже.\n\n"
            "Например: `+79991234567` или `89991234567`",
            reply_markup=get_phone_keyboard(),
        )
        await state.set_state(OrderStates.waiting_for_phone)

    async def process_phone_input(
        self,
        message: Message,
        state: FSMContext,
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
            await message.answer(
                "📱 Пожалуйста, отправьте номер телефона или нажмите кнопку ниже\n\n"
                "Например: `+79991234567` или `89991234567`"
            )
            return None

        # Validate phone number
        if not phone:
            await message.answer("❌ Не удалось получить номер телефона.\n\nПопробуйте еще раз:")
            return None

        try:
            # Parse phone number
            parsed = phonenumbers.parse(phone, "RU")

            # Check if number is valid
            if not phonenumbers.is_valid_number(parsed):
                await message.answer(
                    "❌ Некорректный номер телефона.\n\n"
                    "Пожалуйста, введите корректный номер телефона.\n\n"
                    "Например: `+79991234567` или `89991234567`"
                )
                return None

            # Format to E164 standard (+79991234567)
            formatted_phone = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)

        except NumberParseException:
            await message.answer(
                "❌ Некорректный номер телефона.\n\n"
                "Пожалуйста, введите корректный номер телефона.\n\n"
                "Например: `+79991234567` или `89991234567`"
            )
            return None

        # Save phone number
        await state.update_data(phone_number=formatted_phone)

        # Continue with menu
        main_categories = self.sheets_service.get_main_categories()
        if not main_categories:
            await message.answer("❌ Категории временно недоступны.", reply_markup=get_new_order_keyboard())
            return None

        # Notify
        await message.answer("✅ Номер сохранен!", reply_markup=get_new_order_keyboard())

        await message.answer(
            "🍽️ Выберите раздел меню:\n\n"
            f"<i>Подробное описание блюд можно изучить <a href='{settings.bot.menu_url}'>по ссылке</a></i>.",
            reply_markup=get_main_categories_keyboard(main_categories),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        await state.set_state(OrderStates.selecting_main_category)

    async def process_main_category_selection(
        self,
        callback: CallbackQuery,
        state: FSMContext,
    ) -> None:
        """Handle main category selection."""
        if not callback.data or not callback.message:
            return None

        if isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        main_category = callback.data.split("_", 1)[1]
        subcategories = self.sheets_service.get_subcategories_by_main(main_category)

        if not subcategories:
            await callback.answer("❌ В этом разделе пока нет категорий", show_alert=True)
            return None

        await state.update_data(current_main_category=main_category)

        await callback.message.edit_text(
            f"🍽️ <b>{main_category}</b>\n\nВыберите категорию:\n\n"
            f"<i>Подробное описание блюд можно изучить <a href='{settings.bot.menu_url}'>по ссылке</a></i>.",
            reply_markup=get_subcategories_keyboard(subcategories, main_category),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        await state.set_state(OrderStates.selecting_subcategory)
        await callback.answer()

    async def process_subcategory_selection(
        self,
        callback: CallbackQuery,
        state: FSMContext,
    ) -> None:
        """Handle subcategory selection."""
        if not callback.data or not callback.message:
            return None

        if callback.data.startswith("subcat_page_"):
            return None

        if isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        try:
            parts = callback.data.split("_")

            if len(parts) != 3:
                logger.error(f"Unexpected subcategory format: {callback.data}")
                await callback.answer("❌ Ошибка выбора категории")
                return None

            _, main_category, subcategory = parts

            items = self.sheets_service.get_items_by_subcategory(subcategory)

            if not items:
                await callback.answer("❌ В этой категории пока нет доступных позиций", show_alert=True)
                return None

            await callback.message.edit_text(
                f"🍽️ <b>{main_category} → {subcategory}</b>\n\n"
                f"<i>Подробное описание блюд можно изучить <a href='{settings.bot.menu_url}'>по ссылке</a></i>.",
                reply_markup=get_items_keyboard(items, main_category, subcategory),
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
            await state.set_state(OrderStates.selecting_items)

        except Exception as e:
            logger.error(f"Error in subcategory selection: {e}")
            await callback.answer("❌ Ошибка выбора категории")

        await callback.answer()

    async def process_main_categories_pagination(
        self,
        callback: CallbackQuery,
    ) -> None:
        """Handle main categories pagination."""
        if not callback.data or not callback.message:
            return None

        if isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        try:
            page = int(callback.data.split("_")[2])
            main_categories = self.sheets_service.get_main_categories()

            await callback.message.edit_reply_markup(reply_markup=get_main_categories_keyboard(main_categories, page))
        except (ValueError, IndexError) as e:
            logger.error(f"Error in main categories pagination: {e}")
            await callback.answer("❌ Ошибка пагинации")

        await callback.answer()

    async def process_subcategories_pagination(
        self,
        callback: CallbackQuery,
    ) -> None:
        """Handle subcategories pagination."""
        if not callback.data or not callback.message:
            return None

        if isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        try:
            parts = callback.data.split("_")

            if len(parts) != 4:
                logger.error(f"Unexpected pagination format: {callback.data}")
                await callback.answer("❌ Ошибка пагинации")
                return None

            main_category = parts[2]
            page = int(parts[3])

            subcategories = self.sheets_service.get_subcategories_by_main(main_category)

            await callback.message.edit_reply_markup(
                reply_markup=get_subcategories_keyboard(subcategories, main_category, page)
            )

        except (ValueError, IndexError) as e:
            logger.error(f"Error in subcategories pagination: {e}")
            await callback.answer("❌ Ошибка пагинации")

        await callback.answer()

    async def process_item_pagination(
        self,
        callback: CallbackQuery,
    ) -> None:
        """Handle item pagination."""
        if not callback.data:
            logger.info("Callback has no data.")
            return None

        if not callback.message or isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        try:
            parts = callback.data.split("_")

            if len(parts) != 5:
                logger.error(f"Unexpected callback format: {callback.data}, parts: {parts}")
                await callback.answer("❌ Ошибка в навигации")
                return None

            main_category = str(parts[2])
            subcategory = str(parts[3])
            page_str = str(parts[4])

            if not main_category or not subcategory:
                logger.error(f"Empty category in callback: {callback.data}")
                await callback.answer("❌ Ошибка в навигации")
                return None

            page = int(page_str)
            items = self.sheets_service.get_items_by_subcategory(subcategory)

            if not items:
                await callback.answer("❌ Товары не найдены", show_alert=True)
                return None

            await callback.message.edit_reply_markup(
                reply_markup=get_items_keyboard(items, main_category, subcategory, page), disable_web_page_preview=True
            )

        except (ValueError, IndexError) as e:
            logger.error(f"Error parsing callback data {callback.data}: {e}")
            await callback.answer("❌ Ошибка в навигации")

        await callback.answer()

    async def process_item_selection(
        self,
        callback: CallbackQuery,
    ) -> None:
        """Handle item selection."""
        if not callback.data:
            logger.info("Callback has no data.")
            return None

        if not callback.message:
            logger.info("Callback has no message.")
            return None

        sku = callback.data.split("_")[1]
        item = self.sheets_service.get_item_by_sku(sku)

        if not item:
            await callback.answer("❌ Товар не найден", show_alert=True)
            return None

        await callback.message.answer(
            f"✅ Вы выбрали: *{item['item']}*\n\nЦена: *{item['price']} ₽*\n\nВыберите количество:",
            reply_markup=get_quantity_keyboard(sku),
        )
        await callback.answer()

    async def process_add_to_cart(
        self,
        callback: CallbackQuery,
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

        item = self.sheets_service.get_item_by_sku(sku)
        if not item:
            await callback.answer("❌ Товар не найден", show_alert=True)
            return None

        user_id = callback.from_user.id
        self.cart_service.add_to_cart(user_id, item, quantity)

        await callback.message.delete()
        await callback.message.answer(f"✅ Добавлено *{item['item']}* x *{quantity}* шт. в корзину")
        await callback.answer()

    async def process_view_cart(
        self,
        callback: CallbackQuery,
    ) -> None:
        """Display user's cart."""
        if not callback.data:
            logger.info("Callback has no data.")
            return None

        if not callback.message:
            logger.info("Callback has no message.")
            return None

        user_id = callback.from_user.id
        cart_summary = self.cart_service.get_cart_summary(user_id)

        if "Корзина пуста" in cart_summary:
            await callback.answer(cart_summary, show_alert=True)
            return None

        await callback.message.answer(cart_summary, reply_markup=get_cart_keyboard())
        await callback.answer()

    async def process_back_to_main_categories(
        self,
        callback: CallbackQuery,
    ) -> None:
        """Return to main categories menu."""
        if not callback.message or isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        main_categories = self.sheets_service.get_main_categories()
        await callback.message.edit_text(
            "🍽️ Выберите раздел меню:\n\n"
            f"<i>Подробное описание блюд можно изучить <a href='{settings.bot.menu_url}'>по ссылке</a></i>.",
            reply_markup=get_main_categories_keyboard(main_categories),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        await callback.answer()

    async def process_back_to_categories(
        self,
        callback: CallbackQuery,
        state: FSMContext,
    ) -> None:
        """Return to subcategories of current main category."""
        if not callback.message or isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        user_data = await state.get_data()
        current_main_category = user_data.get("current_main_category")

        if current_main_category:
            subcategories = self.sheets_service.get_subcategories_by_main(current_main_category)

            if subcategories:
                await callback.message.edit_text(
                    f"🍽️ <b>{current_main_category}</b>\n\nВыберите категорию:\n\n"
                    f"<i>Подробное описание блюд можно изучить <a href='{settings.bot.menu_url}'>по ссылке</a></i>.",
                    reply_markup=get_subcategories_keyboard(subcategories, current_main_category),
                    parse_mode="HTML",
                    disable_web_page_preview=True,
                )
                await state.set_state(OrderStates.selecting_subcategory)
                await callback.answer()
                return None

        main_categories = self.sheets_service.get_main_categories()
        await callback.message.edit_text(
            "🍽️ Выберите раздел меню:\n\n"
            f"<i>Подробное описание блюд можно изучить <a href='{settings.bot.menu_url}'>по ссылке</a></i>.",
            reply_markup=get_main_categories_keyboard(main_categories),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        await state.set_state(OrderStates.selecting_main_category)
        await callback.answer()

    async def process_clear_cart(
        self,
        callback: CallbackQuery,
    ) -> None:
        """Clear user's cart."""
        if not callback.message or isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        user_id = callback.from_user.id
        self.cart_service.clear_cart(user_id)

        # Show empty cart message with return button
        await callback.message.edit_text(
            "🛒 Корзина очищена.\n\n Выберите раздел меню:\n\n"
            f"<i>Подробное описание блюд можно изучить <a href='{settings.bot.menu_url}'>по ссылке</a></i>.",
            reply_markup=get_main_categories_keyboard(self.sheets_service.get_main_categories()),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        await callback.answer("🛒 Корзина очищена")

    async def process_cancel_add(
        self,
        callback: CallbackQuery,
    ) -> None:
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

    async def process_confirm_order(
        self,
        callback: CallbackQuery,
        state: FSMContext,
    ) -> None:
        """Confirm and send order."""
        if not callback.from_user:
            logger.info("Callback is not from user.")
            return None

        if not callback.message or isinstance(callback.message, InaccessibleMessage):
            logger.info("Message is inaccessible.")
            return None

        if not self.bot:
            await callback.message.answer("❌ Ошибка сервера.")
            await callback.answer()
            return None

        user_id = callback.from_user.id
        user_data = await state.get_data()

        # Validate required data
        required_fields = {
            "full_name": user_data.get("full_name"),
            "phone_number": user_data.get("phone_number"),
            "booking_date": user_data.get("booking_date"),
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
        cart = self.cart_service.get_cart(user_id)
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
        for i, (_, item_data) in enumerate(cart.items(), 1):
            item_total = item_data["price"] * item_data["quantity"]

            category_info = ""
            if item_data.get("main_category") and item_data.get("subcategory"):
                category_info = f"{item_data['main_category']} → {item_data['subcategory']}"
            elif item_data.get("subcategory"):
                category_info = item_data["subcategory"]

            order_message += (
                f"{i}. *{item_data['item']}*\n"
                f"   Категория: {category_info}\n"
                f"   Цена: *{item_data['price']} ₽* × *{item_data['quantity']}* = *{item_total} ₽*\n\n"
            )

        # Add total amount
        order_message += f"💰 *Итого к оплате: {total_amount} ₽*"

        # Send order to admin chats
        try:
            for group_id in settings.bot.private_group_ids:
                await self.bot.send_message(chat_id=group_id, text=order_message)

            # Clear user's cart
            self.cart_service.clear_cart(user_id)

            # Notify user
            await callback.message.answer(
                f"👍 Спасибо за заказ!\n\n"
                f"Сумма заказа: *{total_amount} ₽*\n\n"
                f"Перейдите в бота @davay_lama_bot для получения карты лояльности."
            )

            # Return to categories
            main_categories = self.sheets_service.get_main_categories()
            await callback.message.answer(
                "🍽️ Выберите раздел меню для нового заказа:\n\n"
                f"<i>Подробное описание блюд можно изучить <a href='{settings.bot.menu_url}'>по ссылке</a></i>.",
                reply_markup=get_main_categories_keyboard(main_categories),
                parse_mode="HTML",
                disable_web_page_preview=True,
            )

        except Exception as e:
            logger.error(f"Error sending order: {e}")
            await callback.message.answer("❌ Ошибка при отправке заказа.")

        await callback.answer()
