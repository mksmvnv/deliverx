"""Basic order and cart behavior without Telegram or Google connections."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

# Settings are normally loaded at import time; tests must not use a local config.
with patch(
    "src.utils.loaders.yaml_loader",
    return_value={
        "bot": {
            "token": "test-token",
            "admin_ids": [],
            "private_group_ids": [123],
            "menu_url": "https://example.com/menu",
        },
        "google": {"sheet_url": "https://example.com/sheet", "credentials_path": "credentials.json"},
        "logger": {"level": "INFO", "format": "%(message)s", "path": "bot.log"},
    },
):
    from src.services.cart import CartService
    from src.services.order import OrderService
    from src.states.order import OrderStates


class CartTests(unittest.TestCase):
    """Check cart totals and isolation between customers."""

    def test_cart_quantities_and_customer_isolation(self):
        """Cart quantities add up without affecting another customer."""
        cart = CartService()
        item = {"sku": "tea", "item": "Чай", "price": 150}
        cart.add_to_cart(1, item, 2)
        cart.add_to_cart(1, item, 1)
        cart.add_to_cart(2, item, 1)

        self.assertEqual(cart.get_cart(1)["tea"]["quantity"], 3)
        self.assertIn("450 ₽", cart.get_cart_summary(1))
        cart.clear_cart(1)
        self.assertFalse(cart.get_cart(1))
        self.assertEqual(cart.get_cart(2)["tea"]["quantity"], 1)


class OrderTests(unittest.IsolatedAsyncioTestCase):
    """Check delivery details and order submission."""

    def setUp(self):
        """Create isolated services and mocked dependencies."""
        self.sheets = MagicMock()
        self.sheets.get_main_categories.return_value = ["Еда"]
        self.cart = CartService()
        self.bot = SimpleNamespace(send_message=AsyncMock())
        self.service = OrderService(self.sheets, self.cart, self.bot)
        self.state = SimpleNamespace(update_data=AsyncMock(), set_state=AsyncMock(), get_data=AsyncMock())
        self.message = SimpleNamespace(text="", answer=AsyncMock())

    async def test_recipient_name_allows_one_word(self):
        """A single name is accepted for the recipient."""
        self.message.text = "Алекс"
        await self.service.process_recipient_name_input(self.message, self.state)
        self.state.update_data.assert_awaited_once_with(full_name="Алекс")
        self.state.set_state.assert_awaited_once_with(OrderStates.waiting_for_phone)

    async def test_empty_address_is_rejected(self):
        """An empty address does not advance the order."""
        self.message.text = "   "
        await self.service.process_address_input(self.message, self.state)
        self.state.update_data.assert_not_awaited()
        self.state.set_state.assert_not_awaited()

    async def test_valid_address_opens_catalog(self):
        """A valid address is saved before showing the catalog."""
        self.message.text = "  ул. Мира, 1  "
        await self.service.process_address_input(self.message, self.state)
        self.state.update_data.assert_awaited_once_with(delivery_address="ул. Мира, 1")
        self.state.set_state.assert_awaited_once_with(OrderStates.selecting_main_category)

    async def test_order_contains_escaped_delivery_details_and_clears_cart(self):
        """Send escaped delivery details and clear the submitted cart."""
        self.cart.add_to_cart(42, {"sku": "tea", "item": "Чай", "price": 150}, 2)
        self.state.get_data.return_value = {
            "full_name": "Аня & Co",
            "phone_number": "+79991234567",
            "booking_date": "25.12.2027 18:30",
            "delivery_address": "ул. <Мира>, 1",
        }
        callback = SimpleNamespace(
            from_user=SimpleNamespace(id=42), message=SimpleNamespace(answer=AsyncMock()), answer=AsyncMock()
        )
        with patch("src.services.order.settings.bot.private_group_ids", [123]):
            await self.service.process_confirm_order(callback, self.state)

        sent = self.bot.send_message.await_args.kwargs
        self.assertEqual(sent["chat_id"], 123)
        self.assertIn("Аня &amp; Co", sent["text"])
        self.assertIn("ул. &lt;Мира&gt;, 1", sent["text"])
        self.assertIn("Сумма заказа: 300 ₽", sent["text"])
        self.assertFalse(self.cart.get_cart(42))

    async def test_missing_address_prevents_order_submission(self):
        """Do not submit an order without a delivery address."""
        self.cart.add_to_cart(42, {"sku": "tea", "item": "Чай", "price": 150})
        self.state.get_data.return_value = {
            "full_name": "Аня",
            "phone_number": "+79991234567",
            "booking_date": "25.12.2027 18:30",
        }
        callback = SimpleNamespace(
            from_user=SimpleNamespace(id=42), message=SimpleNamespace(answer=AsyncMock()), answer=AsyncMock()
        )
        await self.service.process_confirm_order(callback, self.state)
        self.bot.send_message.assert_not_awaited()
        self.assertTrue(self.cart.get_cart(42))


if __name__ == "__main__":
    unittest.main()
