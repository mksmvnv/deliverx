from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    """Order states."""

    waiting_for_date = State()
    waiting_for_phone = State()
    selecting_category = State()
    selecting_items = State()
    viewing_cart = State()
