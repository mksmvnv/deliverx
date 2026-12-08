import logging

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from dishka.integrations.aiogram import FromDishka, inject

from src.services import OrderService
from src.states.order import OrderStates

router = Router()

logger = logging.getLogger(__name__)


@router.message(CommandStart())
@inject
async def handle_start_command(
    message: Message,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle /start command."""
    await order_service.process_start_order(message, state)


@router.message(F.text == "Новый заказ")
@inject
async def handle_new_order_button(
    message: Message,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle new order button."""
    await order_service.process_start_order(message, state)


@router.message(OrderStates.waiting_for_date)
@inject
async def handle_date(
    message: Message,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle date input."""
    await order_service.process_date_input(message, state)


@router.message(OrderStates.waiting_for_recipient_name)
@inject
async def handle_full_name(
    message: Message,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle recipient name input."""
    await order_service.process_recipient_name_input(message, state)


@router.message(OrderStates.waiting_for_phone)
@inject
async def handle_phone(
    message: Message,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle phone number input."""
    await order_service.process_phone_input(message, state)


@router.message(OrderStates.waiting_for_address)
@inject
async def handle_address(
    message: Message,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle delivery address input."""
    await order_service.process_address_input(message, state)


@router.callback_query(F.data.startswith("maincat_"))
@inject
async def handle_main_category_selection(
    callback: CallbackQuery,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle main category selection."""
    await order_service.process_main_category_selection(callback, state)


@router.callback_query(F.data.startswith("subcat_"))
@inject
async def handle_subcategory_selection(
    callback: CallbackQuery,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle subcategory selection."""
    await order_service.process_subcategory_selection(callback, state)


@router.callback_query(F.data.startswith("main_page_"))
@inject
async def handle_main_categories_pagination(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle main categories pagination."""
    await order_service.process_main_categories_pagination(callback)


@router.callback_query(F.data.startswith("sub_page_"))
@inject
async def handle_subcategories_pagination(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle subcategories pagination."""
    await order_service.process_subcategories_pagination(callback)


@router.callback_query(F.data.startswith("item_page_"))
@inject
async def handle_item_pagination(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle item pagination."""
    await order_service.process_item_pagination(callback)


@router.callback_query(F.data.startswith("item_"))
@inject
async def handle_item_selection(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle item selection."""
    await order_service.process_item_selection(callback)


@router.callback_query(F.data.startswith("add_"))
@inject
async def handle_add_to_cart(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle adding item to cart."""
    await order_service.process_add_to_cart(callback)


@router.callback_query(F.data == "view_cart")
@inject
async def view_cart(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Display user's cart."""
    await order_service.process_view_cart(callback)


@router.callback_query(F.data == "back_to_main_categories")
@inject
async def back_to_main_categories(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Return to main categories menu."""
    await order_service.process_back_to_main_categories(callback)


@router.callback_query(F.data == "back_to_categories")
@inject
async def back_to_categories(
    callback: CallbackQuery,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Return to subcategories of current main category."""
    await order_service.process_back_to_categories(callback, state)


@router.callback_query(F.data == "clear_cart")
@inject
async def clear_cart(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Clear user's cart."""
    await order_service.process_clear_cart(callback)


@router.callback_query(F.data == "cancel_add")
@inject
async def handle_cancel_add(
    callback: CallbackQuery,
    order_service: FromDishka[OrderService],
) -> None:
    """Handle cancellation of adding item to cart."""
    await order_service.process_cancel_add(callback)


@router.callback_query(F.data == "confirm_order")
@inject
async def confirm_order(
    callback: CallbackQuery,
    state: FSMContext,
    order_service: FromDishka[OrderService],
) -> None:
    """Confirm and send order."""
    await order_service.process_confirm_order(callback, state)
