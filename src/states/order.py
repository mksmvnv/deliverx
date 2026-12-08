from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    """Order states."""

    waiting_for_date = State()
    waiting_for_recipient_name = State()
    waiting_for_phone = State()
    waiting_for_address = State()
    selecting_main_category = State()
    selecting_subcategory = State()
    selecting_items = State()
    viewing_cart = State()
