from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_main_categories_keyboard(
    main_categories: list[str], page: int = 0, items_per_page: int = 4
) -> InlineKeyboardMarkup:
    """Get keyboard with main categories."""
    builder = InlineKeyboardBuilder()

    start_idx = page * items_per_page
    end_idx = start_idx + items_per_page
    paginated_categories = main_categories[start_idx:end_idx]

    for category in paginated_categories:
        builder.button(text=category, callback_data=f"maincat_{category}")
        builder.adjust(1)

    pagination_buttons = []
    if page > 0:
        pagination_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"main_page_{page - 1}"))
    if end_idx < len(main_categories):
        pagination_buttons.append(InlineKeyboardButton(text="Далее ➡️", callback_data=f"main_page_{page + 1}"))

    if pagination_buttons:
        builder.row(*pagination_buttons)

    builder.row(InlineKeyboardButton(text="🛒 Корзина", callback_data="view_cart"))
    return builder.as_markup()


def get_subcategories_keyboard(
    subcategories: list[str], main_category: str, page: int = 0, items_per_page: int = 4
) -> InlineKeyboardMarkup:
    """Get keyboard with subcategories for a main category."""
    builder = InlineKeyboardBuilder()

    start_idx = page * items_per_page
    end_idx = start_idx + items_per_page
    paginated_subcategories = subcategories[start_idx:end_idx]

    for subcategory in paginated_subcategories:
        builder.button(text=subcategory, callback_data=f"subcat_{main_category}_{subcategory}")
        builder.adjust(1)

    pagination_buttons = []
    if page > 0:
        pagination_buttons.append(
            InlineKeyboardButton(text="⬅️ Назад", callback_data=f"sub_page_{main_category}_{page - 1}")
        )
    if end_idx < len(subcategories):
        pagination_buttons.append(
            InlineKeyboardButton(text="Далее ➡️", callback_data=f"sub_page_{main_category}_{page + 1}")
        )

    if pagination_buttons:
        builder.row(*pagination_buttons)

    back_button = InlineKeyboardButton(text="📂 Назад в главное меню", callback_data="back_to_main_categories")
    cart_button = InlineKeyboardButton(text="🛒 Корзина", callback_data="view_cart")
    builder.row(back_button, cart_button)

    return builder.as_markup()


def get_items_keyboard(
    items: list[dict[str, Any]],
    main_category: str,
    subcategory: str,
    page: int = 0,
    items_per_page: int = 4,
) -> InlineKeyboardMarkup:
    """Get keyboard with items."""
    builder = InlineKeyboardBuilder()

    start_idx = page * items_per_page
    end_idx = start_idx + items_per_page
    paginated_items = items[start_idx:end_idx]

    # Add items
    for item in paginated_items:
        text = f"{item['item']} - {item['price']} ₽"
        builder.button(text=text, callback_data=f"item_{item['sku']}")
        builder.adjust(1)

    # Pagination buttons for items - теперь с основной категорией
    pagination_buttons = []
    if page > 0:
        pagination_buttons.append(
            InlineKeyboardButton(text="⬅️ Назад", callback_data=f"item_page_{main_category}_{subcategory}_{page - 1}")
        )
    if end_idx < len(items):
        pagination_buttons.append(
            InlineKeyboardButton(text="Далее ➡️", callback_data=f"item_page_{main_category}_{subcategory}_{page + 1}")
        )

    if pagination_buttons:
        builder.row(*pagination_buttons)

    # Navigation buttons
    back_button = InlineKeyboardButton(text="📂 Назад к категориям", callback_data="back_to_categories")
    cart_button = InlineKeyboardButton(text="🛒 Корзина", callback_data="view_cart")
    builder.row(back_button, cart_button)

    return builder.as_markup()


def get_cart_keyboard() -> InlineKeyboardMarkup:
    """Get cart keyboard."""
    builder = InlineKeyboardBuilder()

    builder.button(text="✅ Подтвердить заказ", callback_data="confirm_order")
    builder.button(text="🗑️ Очистить корзину", callback_data="clear_cart")
    builder.button(text="📂 Назад в главное меню", callback_data="back_to_main_categories")

    builder.adjust(1)
    return builder.as_markup()


def get_quantity_keyboard(sku: str) -> InlineKeyboardMarkup:
    """Get keyboard for quantity selection."""
    builder = InlineKeyboardBuilder()

    quantities = [1, 2, 3, 4, 5, 6]
    for qty in quantities:
        builder.button(text=str(qty), callback_data=f"add_{sku}_{qty}")

    builder.button(text="Отмена", callback_data="cancel_add")
    builder.adjust(2)
    return builder.as_markup()
