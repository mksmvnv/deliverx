import logging
from pathlib import Path
from typing import Any, cast

import gspread
from google.oauth2.service_account import Credentials

logger = logging.getLogger(__name__)


class GoogleSheetsService:
    """Service for interacting with Google Sheets."""

    def __init__(self, credentials_file: Path) -> None:
        self.credentials_file = credentials_file
        self.client: gspread.Client | None = None
        self.menu_data: dict[str, Any] = {}
        self.main_categories: list[str] = []

    async def connect(self) -> None:
        """Connect to Google Sheets API."""
        try:
            scope = [
                "https://spreadsheets.google.com/feeds",
                "https://www.googleapis.com/auth/drive",
            ]

            creds = Credentials.from_service_account_file(  # type: ignore[no-untyped-call]
                str(self.credentials_file), scopes=scope
            )

            self.client = gspread.authorize(creds)
            logger.info("Connected to Google Sheets")

        except Exception as e:
            logger.error(f"Failed to connect to Google Sheets: {e}")
            raise

    async def fetch_menu(self, sheet_url: str) -> dict[str, Any]:
        """Fetch menu from Google Sheets."""
        if not self.client:
            logger.error("Google Sheets client not initialized. Call connect() first.")
            return {}

        try:
            sheet = self.client.open_by_url(sheet_url)
            worksheet = sheet.get_worksheet(0)

            data = worksheet.get_all_values()

            if not data:
                return {}

            menu: dict[str, Any] = {
                "main_categories": set(),
                "subcategories": set(),
                "categories_by_main": {},
                "items": [],
            }

            for row in data[1:]:
                if len(row) < 6:
                    continue

                item = {
                    "sku": row[0],
                    "main_category": row[1],
                    "subcategory": row[2],
                    "item": row[3],
                    "price": int(row[4]) if row[4].isdigit() else 0,
                    "status": row[5].upper() == "TRUE",
                }

                if item["status"]:
                    menu["main_categories"].add(item["main_category"])

                    menu["subcategories"].add(item["subcategory"])

                    if item["main_category"] not in menu["categories_by_main"]:
                        menu["categories_by_main"][item["main_category"]] = set()
                    menu["categories_by_main"][item["main_category"]].add(item["subcategory"])

                    menu["items"].append(item)

            menu["main_categories"] = sorted(list(menu["main_categories"]))
            menu["subcategories"] = sorted(list(menu["subcategories"]))

            for main_cat in menu["categories_by_main"]:
                menu["categories_by_main"][main_cat] = sorted(list(menu["categories_by_main"][main_cat]))

            self.menu_data = menu
            return menu

        except Exception as e:
            logger.error(f"Failed to fetch menu: {e}")
            return {}

    def get_main_categories(self) -> list[str]:
        """Get list of available main categories (Кухня, Бар)."""
        return cast(list[str], self.menu_data.get("main_categories", []))

    def get_subcategories_by_main(self, main_category: str) -> list[str]:
        """Get subcategories for a main category."""
        categories_by_main = self.menu_data.get("categories_by_main", {})
        return cast(list[str], categories_by_main.get(main_category, []))

    def get_items_by_subcategory(self, subcategory: str) -> list[dict[str, Any]]:
        """Get items filtered by subcategory and availability."""
        items = self.menu_data.get("items", [])
        return [item for item in items if item["subcategory"] == subcategory and item["status"]]

    def get_item_by_sku(self, sku: str) -> dict[str, Any]:
        """Get item by SKU."""
        items = cast(list[dict[str, Any]], self.menu_data.get("items", []))
        for item in items:
            if item["sku"] == sku:
                return item
        return {}
