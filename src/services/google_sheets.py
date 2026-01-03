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

    async def connect(self) -> None:
        """Connect to Google Sheets API."""
        try:
            scope = [
                "https://spreadsheets.google.com/feeds",
                "https://www.googleapis.com/auth/drive",
            ]

            # Type ignore needed because Credentials.from_service_account_file is not typed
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

            menu: dict[str, Any] = {"categories": set(), "items": []}

            for row in data[1:]:
                if len(row) < 5:
                    continue

                item = {
                    "sku": row[0],
                    "category": row[1],
                    "item": row[2],
                    "price": int(row[3]) if row[3].isdigit() else 0,
                    "status": row[4].upper() == "TRUE",
                }

                if item["status"]:
                    menu["categories"].add(item["category"])
                    menu["items"].append(item)

            menu["categories"] = sorted(list(menu["categories"]))
            self.menu_data = menu
            return menu

        except Exception as e:
            logger.error(f"Failed to fetch menu: {e}")
            return {}

    def get_categories(self) -> list[str]:
        """Get list of available categories."""
        categories = self.menu_data.get("categories", [])
        return cast(list[str], categories)

    def get_items_by_category(self, category: str) -> list[dict[str, Any]]:
        """Get items filtered by category and availability."""
        items = self.menu_data.get("items", [])
        return [item for item in items if item["category"] == category and item["status"]]

    def get_item_by_sku(self, sku: str) -> dict[str, Any]:
        """Get item by SKU."""
        items = cast(list[dict[str, Any]], self.menu_data.get("items", []))
        for item in items:
            if item["sku"] == sku:
                return item
        return {}  # Return empty dict instead of None for consistency
