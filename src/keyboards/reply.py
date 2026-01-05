from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder


def get_new_order_keyboard() -> ReplyKeyboardMarkup:
    """Get phone number keyboard."""
    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(
            text="📝 Сделать новый заказ",
        )
    )
    return builder.as_markup(resize_keyboard=True, persistent=True, selective=True)


def get_phone_keyboard() -> ReplyKeyboardMarkup:
    """Get phone number keyboard."""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="📱 Поделиться номером", request_contact=True))
    return builder.as_markup(resize_keyboard=True)
