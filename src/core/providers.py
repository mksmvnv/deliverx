from pathlib import Path

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from dishka import Provider, Scope, provide

from src.core.config import settings
from src.services import CartService, GoogleSheetsService, OrderService


class ServiceProvider(Provider):
    """Service provider for DI container."""

    def __init__(self, credentials_path: str | Path) -> None:
        super().__init__()
        self.credentials_path = Path(credentials_path)

    @provide(scope=Scope.APP)
    def provide_bot(self) -> Bot:
        """Provide Bot instance."""
        return Bot(
            token=settings.bot.token.get_secret_value(), default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN)
        )

    @provide(scope=Scope.APP)
    def provide_google_sheets_service(self) -> GoogleSheetsService:
        """Provide Google Sheets service."""
        return GoogleSheetsService(self.credentials_path)

    @provide(scope=Scope.APP)
    def provide_cart_service(self) -> CartService:
        """Provide cart service."""
        return CartService()

    @provide(scope=Scope.REQUEST)
    async def provide_order_service(
        self, sheets_service: GoogleSheetsService, cart_service: CartService, bot: Bot
    ) -> OrderService:
        """Provide order service."""
        return OrderService(
            sheets_service=sheets_service,
            cart_service=cart_service,
            bot=bot,
        )
