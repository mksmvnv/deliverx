# deliverx 🛒

deliverx — Telegram-бот для заказа еды с доставкой. Покупатель выбирает желаемые дату и время, указывает получателя, телефон и адрес, собирает корзину и отправляет заказ. Каталог загружается из Google Sheets, заказ поступает в настроенные Telegram-группы.

## Запуск

Требуются Python 3.13, [uv](https://docs.astral.sh/uv/), Telegram-бот и сервисный аккаунт Google с доступом к таблице меню.

1. Создайте `.config/settings.yaml` и файл ключа сервисного аккаунта Google. Не добавляйте их в Git.
2. Укажите настройки по примеру ниже и предоставьте сервисному аккаунту доступ к таблице.
3. Установите зависимости командой `uv sync` и запустите бота: `uv run python -m src.bot`.

```yaml
bot:
  token: "TELEGRAM_BOT_TOKEN"
  admin_ids: [123456789]
  private_group_ids: [-1001234567890]
  welcome_photo_path: static/welcome.png
  menu_url: "https://example.com/menu"
google:
  sheet_url: "https://docs.google.com/spreadsheets/d/EXAMPLE/edit"
  credentials_path: .config/credentials.json
logger:
  level: INFO
  format: "%(asctime)s %(levelname)s %(name)s: %(message)s"
  path: .logs/bot.log
```

### Ключ сервисного аккаунта Google

Файл `.config/credentials.json` — это JSON-ключ сервисного аккаунта Google. Его нужно скачать при создании ключа сервисного аккаунта в Google Cloud и сохранить по пути из `google.credentials_path`. Структура файла выглядит примерно так:

```json
{
  "type": "service_account",
  "project_id": "example-project",
  "private_key_id": "EXAMPLE_KEY_ID",
  "private_key": "-----BEGIN PRIVATE KEY-----\nEXAMPLE_PRIVATE_KEY\n-----END PRIVATE KEY-----\n",
  "client_email": "example-service@example-project.iam.gserviceaccount.com",
  "client_id": "123456789012345678901",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/example-service%40example-project.iam.gserviceaccount.com",
  "universe_domain": "googleapis.com"
}
```

Это только пример: подставлять в него значения вручную не нужно. Настоящий файл содержит секретный ключ; не добавляйте его в Git и не публикуйте. В Google Cloud необходимо включить Google Sheets API и Google Drive API, а таблицу открыть для адреса `client_email` из скачанного файла.

Перед запуском создайте каталог `.logs`. Бот должен иметь возможность писать в указанные группы. Команда `/groupid`, доступная администраторам, показывает ID текущего чата; `/update` обновляет каталог.

Первый лист таблицы содержит строку заголовков и затем строки с полями в таком порядке: `sku`, основной раздел, категория, название, цена целым числом и статус `TRUE` для активного товара. Для каждого товара нужен уникальный SKU. Ссылка `menu_url` ведёт на описание меню и показывается покупателю.

Доступен также запуск через Docker Compose: `docker compose up --build -d`. Каталог `.config` должен существовать до сборки образа; он копируется в образ, поэтому такой образ нельзя публиковать с реальными секретами.

Дата и время являются пожеланием покупателя: бот не проверяет интервалы доставки, не рассчитывает её стоимость и не принимает оплату. Состояния заказов и корзины хранятся в памяти и теряются при перезапуске.

## Проверка

Запустите базовые тесты командой `make test` или `uv run python -m unittest discover -s tests -v`. Тесты не обращаются к Telegram и Google и не требуют локального файла настроек.
