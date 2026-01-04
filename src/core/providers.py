from pathlib import Path

from dishka import Provider, Scope, provide

from src.services import CartService, GoogleSheetsService


class ServiceProvider(Provider):
    """Service provider for DI container."""

    def __init__(self, credentials_path: str | Path) -> None:
        super().__init__()
        self.credentials_path = Path(credentials_path)

    @provide(scope=Scope.APP)
    def provide_google_sheets_service(self) -> GoogleSheetsService:
        """Provide Google Sheets service."""
        return GoogleSheetsService(self.credentials_path)

    @provide(scope=Scope.APP)
    def provide_cart_service(self) -> CartService:
        """Provide cart service."""
        return CartService()
