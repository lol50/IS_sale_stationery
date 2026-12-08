# CLIENT.md — Толстый клиент ИС сети магазинов канцтоваров

## 1. Назначение клиента

`client/` — единственное приложение системы: desktop-программа на PySide6 для
Windows 11, которая подключается напрямую к PostgreSQL через SQLAlchemy. Backend,
REST API или другой сервер отсутствуют — вся бизнес-логика, валидация ввода и
работа с базой данных выполняются внутри самого клиента.

Приложение позволяет:

- войти в систему по логину/паролю с ролью `ADMIN` или `EMPLOYEE`;
- вести справочники категорий, товаров, магазинов, поставщиков и сотрудников (CRUD);
- просматривать остатки товаров по магазинам;
- оформлять поставки (увеличивают остаток) и продажи (уменьшают остаток) с проверкой
  достаточности товара на складе;
- искать и фильтровать товары, остатки, поставки и продажи.

## 2. Архитектура

```
PySide6 (UI: окна, диалоги, виджеты)
        ↓  вызывает методы сервисов, показывает QMessageBox при AppError
Service (app/services) — бизнес-логика, валидация, транзакции
        ↓  вызывает методы репозиториев внутри session_scope()
Repository (app/repositories) — SQLAlchemy-запросы (select/add/delete)
        ↓
SQLAlchemy Session / Engine (app/db)
        ↓
PostgreSQL
```

Правила разделения ответственности, соблюдённые во всём коде:

- **UI не содержит SQL и не содержит бизнес-логики.** Виджет вызывает метод сервиса
  и либо обновляет таблицу, либо показывает `QMessageBox` с сообщением из
  перехваченного исключения.
- **Service не работает с SQLAlchemy напрямую по мелочам** — он открывает одну
  транзакцию (`session_scope()`) и делегирует запросы репозиториям, добавляя поверх
  проверки (валидация, права доступа, целостность) и, для продаж/поставок,
  координацию нескольких репозиториев в одной транзакции.
- **Repository не содержит бизнес-правил** — только построение и выполнение
  запросов (`select`, `add`, `delete`, фильтры) для одной сущности.

Пример потока для простого CRUD (категория):

```
CategoriesWidget._on_add()
      → CategoryDialog (ввод имени)
      → CategoryService.create(actor, name)
            → ensure_admin(actor)                      # проверка роли
            → CategoryRepository.get_by_name(...)       # проверка дубликата
            → CategoryRepository.add(...)
      → CategoriesWidget.refresh()
```

Пример потока для сложной транзакционной операции (продажа):

```
SalesWidget._on_new_sale()
      → SaleDialog (магазин + позиции через LineItemsTable)
      → SaleService.create_sale(actor, store_id, items)
            └─ session_scope():                         # одна транзакция
                 StoreRepository.get_by_id             # магазин существует?
                 для каждой позиции:
                     ProductRepository.get_by_id        # товар существует?
                     StockRepository.get_by_store_and_product(for_update=True)
                     проверка quantity >= запрошенного   # иначе InsufficientStockError
                     создание SaleItem
                     stock.quantity -= quantity
                 sale.total_amount = сумма позиций
      → SalesWidget.refresh()
```

## 3. Структура проекта

```
client/
├── app/
│   ├── core/
│   │   ├── config.py         # чтение .env, DatabaseSettings
│   │   ├── crypto.py         # токены enc:v1: (Fernet) и Windows DPAPI
│   │   ├── connection_profile.py  # зашифрованный профиль подключения в %APPDATA%
│   │   └── security.py       # hash_password/verify_password (bcrypt)
│   ├── db/
│   │   ├── base.py           # Base(DeclarativeBase) — общий для всех моделей
│   │   └── session.py        # configure_engine/get_engine, SessionFactory, session_scope()
│   ├── models/                # SQLAlchemy ORM-модели, по одной сущности на файл
│   │   ├── enums.py           # UserRole
│   │   ├── user.py, store.py, category.py, product.py, supplier.py,
│   │   │   stock.py, purchase.py (Purchase, PurchaseItem), sale.py (Sale, SaleItem)
│   ├── repositories/           # CRUD и запросы, один класс на сущность
│   ├── services/                # бизнес-логика
│   │   ├── exceptions.py       # AppError и наследники + describe_error()
│   │   ├── permissions.py      # ensure_admin(actor)
│   │   ├── auth_service.py     # AuthService, CurrentUser
│   │   └── *_service.py        # по одному сервису на сущность/операцию
│   ├── ui/
│   │   ├── windows/            # LoginWindow, MainWindow
│   │   ├── dialogs/            # диалоги создания/редактирования одной записи
│   │   └── widgets/            # содержимое вкладок (таблица + тулбар + фильтры)
│   ├── seed.py                  # наполнение БД тестовыми данными
│   └── main.py                  # точка входа
├── tests/                        # pytest, тестируют слой services
├── requirements.txt
└── build.ps1                     # сборка .exe через PyInstaller
```

## 4. Основные классы

### Конфигурация и БД

- **`app.core.config.DatabaseSettings`** — dataclass с параметрами подключения и
  свойством `url` (`sqlalchemy.engine.URL`, в строковом виде пароль маскируется;
  поле `password` исключено из `repr`). `get_database_settings()` читает
  `DATABASE_HOST/PORT/NAME/USER/PASSWORD` из `.env`. Это нужно только alembic, seed
  и тестам; `DATABASE_PASSWORD` может быть и токеном `enc:v1:`.
- **`app.core.crypto`** — `encrypt_secret`/`decrypt_secret`: пароль БД в виде токена
  `enc:v1:` (Fernet, мастер-ключ из `STATIONERY_MASTER_KEY`, встроенного при сборке
  модуля `_master_key.py` или `client/master.key`); `dpapi_protect`/`dpapi_unprotect`
  — шифрование Windows DPAPI для данных на диске.
- **`app.core.connection_profile`** — `ConnectionProfile` (сервер, порт, БД,
  пользователь, токен пароля), `load_profile`/`save_profile`. Профиль хранится в
  `%APPDATA%\StationeryStore\connection.dat`, зашифрованный DPAPI.
- **`app.services.connection_service.check_connection`** — пробное подключение
  (таймаут 5 с) и проверка, что миграции применены. Ошибки превращаются в
  понятные сообщения без технических подробностей.
- **`app.ui.dialogs.db_connection_dialog`** — `DbConnectionDialog` (окно
  «Подключение к базе данных», принимает только зашифрованный пароль) и
  `EncryptPasswordDialog` (получение токена из настоящего пароля администратором).
- **`app.tools.db_secret`** — CLI: `genkey`, `encrypt`, `bake`.
- **`app.core.security`** — `hash_password`/`verify_password` на основе `bcrypt`
  (пароли никогда не хранятся и не сравниваются в открытом виде).
- **`app.db.base.Base`** — общий `DeclarativeBase` для всех моделей.
- **`app.db.session`** — единственные на всё приложение engine и `SessionFactory`.
  Engine создаётся лениво: `main.py` вызывает `configure_engine(...)` с настройками
  из сохранённого профиля (или из окна подключения), а `get_engine()` без такого
  вызова берёт настройки из `.env`;
  `session_scope()` — контекстный менеджер, который открывает `Session`, коммитит
  при успехе, откатывает при любом исключении и всегда закрывает сессию. Все
  репозитории и сервисы используют только его — отдельное подключение на каждый
  запрос не создаётся.

### Модели (`app.models`)

Одна модель — одна таблица (см. [DATABASE.md](DATABASE.md) для полной схемы):
`User`, `Store`, `Category`, `Product`, `Supplier`, `Stock`, `Purchase`,
`PurchaseItem`, `Sale`, `SaleItem`. Все объявлены в стиле SQLAlchemy 2.x
(`Mapped[...]`, `mapped_column(...)`, `relationship(...)`), с типизацией и без
использования `Any`.

### Репозитории (`app.repositories`)

- **`BaseRepository[ModelT]`** — дженерик с `get_by_id`, `list_all`, `add`,
  `delete`; принимает `Session` как параметр каждого метода (репозитории не хранят
  состояние сессии — её жизненным циклом управляет только `session_scope()`).
- Специализированные репозитории добавляют точечные запросы: `ProductRepository`
  (`get_by_sku`, `search` с фильтрами по тексту/категории/активности),
  `StockRepository` (`get_by_store_and_product` с опциональной блокировкой строки
  `for_update=True` для безопасного изменения остатка при конкурентных операциях,
  `list_by_store`), `PurchaseRepository`/`SaleRepository` (`search` с фильтрами по
  магазину/поставщику/сотруднику/датам), `UserRepository` (`get_by_login`).

### Сервисы (`app.services`)

- **`app.services.exceptions`** — `AppError` (база) и подклассы `ValidationError`,
  `NotFoundError`, `DuplicateError`, `InsufficientStockError`, `AuthenticationError`,
  `PermissionDeniedError`. Функция `describe_error(exc)` превращает `AppError` в его
  сообщение, а неожиданное исключение SQLAlchemy (`OperationalError`,
  `IntegrityError`, ...) — в общее понятное сообщение, не показывая traceback.
- **`app.services.permissions.ensure_admin(actor)`** — единственная точка проверки
  роли для административных операций; выбрасывает `PermissionDeniedError`.
- **`AuthService.login(login, password) -> CurrentUser`** — проверяет логин, хеш
  пароля и активность аккаунта. **`CurrentUser`** — неизменяемый снимок текущего
  пользователя (`id`, `full_name`, `login`, `role`, `store_id`, свойство
  `is_admin`), который живёт всё время работы приложения и передаётся в каждый
  вызов сервиса как параметр `actor` — это и есть простая ролевая модель проекта
  (без отдельной таблицы прав и без сложного RBAC).
- **`CategoryService`, `StoreService`, `SupplierService`, `ProductService`,
  `UserService`** — стандартный CRUD: `list_*`, `create`, `update`, `delete`
  (для `Store`/`Product`/`User` — деактивация `is_active=False` вместо физического
  удаления, чтобы не потерять историю поставок/продаж), с валидацией входных данных
  и проверкой уникальности (артикул, логин, название категории).
- **`StockService.list_stocks(actor, store_id, text)`** — отдаёт остатки; для
  `EMPLOYEE` принудительно ограничивает выборку его собственным магазином и
  запрещает запрос чужого магазина (`PermissionDeniedError`).
- **`PurchaseService.create_purchase(actor, supplier_id, store_id, items)`** и
  **`SaleService.create_sale(actor, store_id, items)`** — единственные операции,
  которые изменяют остатки; описаны подробно в разделах 7–8.

### UI (`app.ui`)

- **`LoginWindow`** (`QDialog`) — форма логина/пароля, вызывает `AuthService`,
  при ошибке показывает `QMessageBox` и не закрывается.
- **`MainWindow`** (`QMainWindow`) — после входа строит `QTabWidget`: вкладка
  «Товары» и «Остатки» видны всем, «Продажи» — всем (для `EMPLOYEE` магазин в
  диалоге продажи зафиксирован), а «Категории», «Магазины», «Поставщики»,
  «Сотрудники», «Поставки» добавляются только если `current_user.is_admin`.
- **Диалоги** (`app.ui.dialogs`) — по одному на сущность/операцию:
  `CategoryDialog`, `StoreDialog`, `SupplierDialog`, `ProductDialog`, `UserDialog`
  (простые формы `QFormLayout`), `PurchaseDialog`/`SaleDialog` (выбор
  поставщика/магазина + таблица позиций через переиспользуемый компонент
  `LineItemsTable`).
- **`LineItemsTable`** (`app.ui.widgets.line_items_table`) — общая таблица строк
  «товар / Количество / цена / сумма» для диалогов поставки и продажи; для продажи
  цена берётся из каталога и недоступна для редактирования, для поставки —
  редактируется вручную (закупочная цена может отличаться от розничной).
- **Виджеты вкладок** (`app.ui.widgets.*_widget`) — каждый содержит `QTableWidget`,
  тулбар кнопок (доступных только при наличии прав) и, где уместно, фильтры
  (`QLineEdit` для поиска, `QComboBox` для категории/магазина, `QDateEdit` для
  диапазона дат). Все вызовы сервисов обёрнуты в `try/except (AppError,
  SQLAlchemyError)` с выводом `describe_error(exc)` через `QMessageBox` — ни одно
  необработанное исключение не должно доходить до пользователя как traceback.

## 5. Авторизация

1. `app/main.py` создаёт `QApplication`, затем модально показывает `LoginWindow`.
2. Пользователь вводит логin/пароль → `LoginWindow._on_login()` вызывает
   `AuthService.login(...)`.
3. `AuthService` находит пользователя по логину (`UserRepository.get_by_login`),
   сверяет пароль через `verify_password` (bcrypt) и проверяет `is_active`; при
   любой проблеме выбрасывает `AuthenticationError` с понятным текстом
   («Неверный логин или пароль.», «Учётная запись отключена...»).
   Если PostgreSQL недоступен, `SQLAlchemyError` перехватывается отдельно с
   сообщением о проблеме подключения.
4. При успехе `LoginWindow.current_user` заполняется объектом `CurrentUser`, диалог
   принимается (`accept()`), и `main()` строит `MainWindow(current_user)`.
5. `CurrentUser` передаётся как параметр `actor` во все дальнейшие вызовы сервисов —
   это единственный источник информации о том, кто выполняет операцию и с какими
   правами.

## 6. CRUD

На примере категорий (остальные справочники — по той же схеме):

- `CategoriesWidget` при создании строит `QTableWidget` и загружает данные через
  `CategoryService.list_categories()`.
- Кнопка «Добавить»/«Изменить» открывает `CategoryDialog`; при подтверждении
  (`dialog.exec()` вернул `Accepted`) виджет вызывает
  `CategoryService.create(actor, name)` или `.update(actor, id, name)`.
- Сервис проверяет права (`ensure_admin`), валидирует ввод (непустое имя),
  проверяет уникальность имени через `CategoryRepository.get_by_name`, затем
  выполняет `CategoryRepository.add`/изменение поля внутри `session_scope()`.
- Кнопка «Удалить» вызывает `CategoryService.delete`, который сначала проверяет
  через `ProductRepository.search(category_id=...)`, что к категории не привязаны
  товары (иначе — `ValidationError` с понятным текстом), и только потом удаляет
  запись.
- Любое исключение (`AppError` или `SQLAlchemyError`) перехватывается в виджете и
  показывается как `QMessageBox.warning`; таблица обновляется (`refresh()`) только
  при успехе.

`Store`, `Product`, `User` вместо физического удаления используют
`set_active(actor, id, False)` — данные не теряются, а перестают быть активными
(не предлагаются в новых поставках/продажах, не отображаются как активные в списках
для `EMPLOYEE`).

## 7. Продажи

Полный поток от клика до записи в БД:

```
SalesWidget._on_new_sale()
    → собирает списки активных магазинов (для EMPLOYEE — только его магазин)
      и активных товаров
    → открывает SaleDialog(actor, stores, products)
         └─ пользователь выбирает магазин (для EMPLOYEE combobox отключён)
            и добавляет позиции через LineItemsTable (цена = текущая цена товара,
            только для чтения; сумма позиции и итог считаются на лету)
    → если dialog.exec() == Accepted:
         SaleService.create_sale(actor, dialog.store_id, items)
             ├─ проверка прав: EMPLOYEE не может продавать в чужом магазине
             ├─ проверка: список позиций не пуст, количества и цены положительны
             └─ session_scope():                      # одна транзакция
                  StoreRepository.get_by_id(store_id)  # магазин существует
                  создаётся Sale(total_amount=0), flush() → получает sale.id
                  для каждой позиции:
                      ProductRepository.get_by_id      # товар существует
                      StockRepository.get_by_store_and_product(for_update=True)
                      if остаток < запрошенного:
                          raise InsufficientStockError(товар, доступно, запрошено)
                      создаётся SaleItem
                      stock.quantity -= quantity
                      total += price * quantity
                  sale.total_amount = total
    → SalesWidget.refresh() обновляет таблицу продаж
```

`InsufficientStockError` формирует сообщение вида «Недостаточно товара «...» на
складе. Доступно: N шт. Запрошено: M шт.» — именно его видит пользователь в
`QMessageBox`, без каких-либо технических деталей.

## 8. Поставки

Поток аналогичен продаже, но остаток увеличивается, а не уменьшается, и цена в
`LineItemsTable` редактируется вручную (закупочная цена):

```
PurchasesWidget._on_new_purchase()
    → открывает PurchaseDialog(suppliers, stores, products)
    → PurchaseService.create_purchase(actor, supplier_id, store_id, items)
         ├─ ensure_admin(actor)                        # только ADMIN оформляет поставки
         ├─ проверка: позиции не пусты, количества и цены положительны
         └─ session_scope():
              проверка существования поставщика и магазина
              создаётся Purchase(total_amount=0), flush()
              для каждой позиции:
                  проверка существования товара
                  создаётся PurchaseItem
                  StockRepository.get_by_store_and_product(for_update=True)
                  если строки остатка ещё нет — создаётся с quantity=0
                  stock.quantity += quantity
                  total += price * quantity
              purchase.total_amount = total
    → PurchasesWidget.refresh()
```

## 9. Транзакции

`create_sale` и `create_purchase` — единственные операции, которые одновременно
пишут в документ (шапка + позиции) и изменяют `stocks`. Обе выполняются внутри
одного вызова `session_scope()`: это означает один `Session`, один commit в конце
и один rollback при любом исключении внутри блока. Если, например, второй товар в
продаже оказался недоступен в нужном количестве, `InsufficientStockError`
выбрасывается **до** commit — откатываются и уже созданные `SaleItem`, и уменьшение
остатка по первому товару, и сама запись `Sale`. Пользователь либо видит полностью
оформленный документ с корректно изменёнными остатками, либо не видит вообще
никаких изменений — промежуточного состояния «продажа создана, а остаток не
уменьшен» быть не может.

Дополнительно `StockRepository.get_by_store_and_product(..., for_update=True)`
использует `SELECT ... FOR UPDATE`, блокируя строку остатка до конца транзакции —
это защищает от гонок при одновременном оформлении двух продаж одного товара из
разных окон/сессий.

## 10. Запуск

Из корня репозитория:

```bash
cp .env.example .env                 # 1. задать пароли в .env
docker compose up -d                 # 2. поднять PostgreSQL
cd client
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt      # 3. зависимости
cd ..
alembic upgrade head                 # 4. миграции
cd client
python -m app.seed                   # 5. тестовые данные
python -m app.tools.db_secret genkey # 6. мастер-ключ для шифрования пароля БД
python -m app.main                   # 7. запуск клиента (откроется окно подключения)
```

Настройка пароля и прав роли клиента описана в [README.md](README.md).

## 11. Сборка EXE

```powershell
cd client
.\build.ps1
```

Скрипт создаёт/переиспользует `.venv`, ставит зависимости из `requirements.txt` и
запускает:

```powershell
pyinstaller --noconfirm --onefile --windowed --name StationeryStore app\main.py
```

Результат — `client\dist\StationeryStore.exe`, однофайловый исполняемый файл,
запускаемый на Windows 11 без установленного Python. Перед PyInstaller скрипт
выполняет `python -m app.tools.db_secret bake`, который встраивает `master.key` в
сборку. Без ключа сборка останавливается. Файл `.env` рядом с `.exe` не нужен:
при первом запуске открывается окно «Подключение к базе данных», куда вводится
зашифрованный пароль. PostgreSQL при этом должен быть запущен
отдельно — сборка `.exe` не включает базу данных.
