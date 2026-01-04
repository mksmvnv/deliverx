import logging
from typing import Any

logger = logging.getLogger(__name__)


class CartService:
    """Service for managing shopping carts."""

    def __init__(self) -> None:
        self.user_carts: dict[int, dict[str, Any]] = {}

    def add_to_cart(self, user_id: int, item: dict[str, Any], quantity: int = 1) -> None:
        """Add item to user's cart."""
        if user_id not in self.user_carts:
            self.user_carts[user_id] = {}

        sku = item["sku"]
        if sku in self.user_carts[user_id]:
            self.user_carts[user_id][sku]["quantity"] += quantity
        else:
            self.user_carts[user_id][sku] = {
                "item": item["item"],
                "main_category": item.get("main_category", ""),
                "subcategory": item.get("subcategory", ""),
                "price": item["price"],
                "quantity": quantity,
            }

    def remove_from_cart(self, user_id: int, sku: str) -> None:
        """Remove item from user's cart."""
        if user_id in self.user_carts and sku in self.user_carts[user_id]:
            del self.user_carts[user_id][sku]

    def clear_cart(self, user_id: int) -> None:
        """Clear user's cart."""
        if user_id in self.user_carts:
            self.user_carts[user_id] = {}

    def get_cart(self, user_id: int) -> dict[str, Any]:
        """Get user's cart."""
        return self.user_carts.get(user_id, {})

    def get_cart_summary(self, user_id: int) -> str:
        """Get formatted cart summary."""
        cart = self.get_cart(user_id)
        if not cart:
            return "🛒 Корзина пуста"

        summary = "🛒 *Ваша корзина:*\n\n"
        total = 0

        for i, (_, item_data) in enumerate(cart.items(), 1):
            item_total = item_data["price"] * item_data["quantity"]
            total += item_total
            summary += f"{i}. {item_data['item']}\n"

            category_info = ""
            if item_data.get("main_category") and item_data.get("subcategory"):
                category_info = f"   Раздел: {item_data['main_category']} → {item_data['subcategory']}\n"
            elif item_data.get("subcategory"):
                category_info = f"   Категория: {item_data['subcategory']}\n"

            summary += category_info
            summary += f"   *{item_data['price']} ₽* x *{item_data['quantity']}* = *{item_total} ₽*\n"

        summary += f"\n💰 *Итого: {total} ₽*"
        return summary

    def get_cart_for_order(self, user_id: int) -> list[str]:
        """Get cart items formatted for order."""
        cart = self.get_cart(user_id)
        order_lines: list[str] = []

        for sku, item_data in cart.items():
            category = f"{item_data.get('main_category', '')} → {item_data.get('subcategory', '')}"
            line = f"{sku} {category} {item_data['item']} {item_data['price']} ₽ x {item_data['quantity']}"
            order_lines.append(line)

        return order_lines
