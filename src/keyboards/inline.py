from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_categories_keyboard(
    categories: list[str], page: int = 0, items_per_page: int = 6
) -> InlineKeyboardMarkup:
    """Get keyboard with categories."""
    builder = InlineKeyboardBuilder()

    start_idx = page * items_per_page
    end_idx = start_idx + items_per_page
    paginated_categories = categories[start_idx:end_idx]

    # Add categories as buttons (2 columns)
    for category in paginated_categories:
        builder.button(text=category, callback_data=f"category_{category}")

    builder.adjust(2)

    # Pagination buttons (second to last row)
    pagination_buttons = []
    if page > 0:
        pagination_buttons.append(
            InlineKeyboardButton(text="⬅️", callback_data=f"cat_page_{page - 1}")
        )
    if end_idx < len(categories):
        pagination_buttons.append(
            InlineKeyboardButton(text="➡️", callback_data=f"cat_page_{page + 1}")
        )

    if pagination_buttons:
        builder.row(*pagination_buttons)

    # Cart button (always last row)
    builder.row(InlineKeyboardButton(text="🛒 Корзина", callback_data="view_cart"))

    return builder.as_markup()


def get_items_keyboard(
    items: list[dict[str, Any]], category: str, page: int = 0, items_per_page: int = 6
) -> InlineKeyboardMarkup:
    """Get keyboard with items."""
    builder = InlineKeyboardBuilder()

    start_idx = page * items_per_page
    end_idx = start_idx + items_per_page
    paginated_items = items[start_idx:end_idx]

    # Add items in rows of 2
    for i in range(0, len(paginated_items), 2):
        row_items = paginated_items[i : i + 2]
        row_buttons = []

        for item in row_items:
            row_buttons.append(
                InlineKeyboardButton(
                    text=f"{item['item']} - {item['price']} ₽",
                    callback_data=f"item_{item['sku']}",
                )
            )

        if row_buttons:
            builder.row(*row_buttons)

    # Pagination buttons for items (moved before navigation buttons)
    pagination_buttons = []
    if page > 0:
        pagination_buttons.append(
            InlineKeyboardButton(text="⬅️", callback_data=f"item_page_{category}_{page - 1}")
        )
    if end_idx < len(items):
        pagination_buttons.append(
            InlineKeyboardButton(text="➡️", callback_data=f"item_page_{category}_{page + 1}")
        )

    if pagination_buttons:
        builder.row(*pagination_buttons)

    # Navigation buttons (now at the bottom)
    back_button = InlineKeyboardButton(
        text="📂 Назад к категориям", callback_data="back_to_categories"
    )
    cart_button = InlineKeyboardButton(text="🛒 Корзина", callback_data="view_cart")
    builder.row(back_button, cart_button)

    return builder.as_markup()


def get_cart_keyboard() -> InlineKeyboardMarkup:
    """Get cart keyboard."""
    builder = InlineKeyboardBuilder()

    builder.button(text="✅ Подтвердить заказ", callback_data="confirm_order")
    builder.button(text="🗑️ Очистить корзину", callback_data="clear_cart")
    builder.button(text="📂 Вернуться в меню", callback_data="back_to_categories")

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
