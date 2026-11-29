# База данных

## Назначение

База данных PostgreSQL `stationery` хранит все данные информационной системы сети
магазинов канцтоваров: пользователей (сотрудников), магазины, справочники категорий
и поставщиков, товары, остатки товаров по магазинам, а также историю поставок и
продаж. Работа с ней ведётся исключительно через SQLAlchemy-модели толстого клиента
(см. [CLIENT.md](CLIENT.md)); схема управляется миграциями Alembic
(`alembic/versions/0001_initial_schema.py`).

## Таблицы

### `categories` — справочник категорий товаров

| Поле   | Тип           | Ограничения          |
|--------|---------------|----------------------|
| `id`   | `INTEGER`     | PK                   |
| `name` | `VARCHAR(100)`| `NOT NULL`, `UNIQUE` |

### `stores` — магазины сети

| Поле        | Тип            | Ограничения |
|-------------|----------------|-------------|
| `id`        | `INTEGER`      | PK          |
| `name`      | `VARCHAR(150)` | `NOT NULL`  |
| `address`   | `VARCHAR(255)` | `NOT NULL`  |
| `is_active` | `BOOLEAN`      | `NOT NULL`, по умолчанию `TRUE` |

Магазины не удаляются физически — при выводе из эксплуатации выставляется
`is_active = FALSE`, чтобы не потерять историю продаж/поставок этого магазина.

### `suppliers` — поставщики

| Поле              | Тип            | Ограничения |
|-------------------|----------------|-------------|
| `id`              | `INTEGER`      | PK          |
| `name`            | `VARCHAR(150)` | `NOT NULL`  |
| `contact_person`  | `VARCHAR(150)` | `NOT NULL`  |
| `phone`           | `VARCHAR(30)`  | `NOT NULL`  |
| `email`           | `VARCHAR(150)` | `NOT NULL`  |
| `address`         | `VARCHAR(255)` | `NOT NULL`  |

Поставщик, у которого есть зарегистрированные поставки, не может быть удалён
(проверка на уровне `SupplierService`) — иначе история поставок потеряла бы ссылку.

### `products` — товары

| Поле          | Тип             | Ограничения                                   |
|---------------|-----------------|------------------------------------------------|
| `id`          | `INTEGER`       | PK                                             |
| `name`        | `VARCHAR(200)`  | `NOT NULL`                                     |
| `sku`         | `VARCHAR(50)`   | `NOT NULL`, `UNIQUE` (артикул)                 |
| `category_id` | `INTEGER`       | `NOT NULL`, FK → `categories.id`               |
| `price`       | `NUMERIC(10,2)` | `NOT NULL` (текущая розничная цена)            |
| `unit`        | `VARCHAR(20)`   | `NOT NULL` (единица измерения: шт, уп, ...)    |
| `is_active`   | `BOOLEAN`       | `NOT NULL`, по умолчанию `TRUE`                |

`price` хранится как `NUMERIC`, а не `FLOAT`, чтобы избежать ошибок округления
денежных значений. Товар деактивируется (`is_active = FALSE`), а не удаляется —
это сохраняет ссылочную целостность истории поставок/продаж, где он уже фигурирует.

### `users` — сотрудники системы

| Поле             | Тип                          | Ограничения                          |
|------------------|-------------------------------|---------------------------------------|
| `id`             | `INTEGER`                    | PK                                    |
| `full_name`      | `VARCHAR(150)`                | `NOT NULL`                            |
| `login`          | `VARCHAR(50)`                 | `NOT NULL`, `UNIQUE`                  |
| `password_hash`  | `VARCHAR(255)`                | `NOT NULL` (хеш bcrypt, не пароль)    |
| `role`           | `ENUM('ADMIN', 'EMPLOYEE')`   | `NOT NULL`                            |
| `store_id`       | `INTEGER`                    | `NULL`, FK → `stores.id`              |
| `is_active`      | `BOOLEAN`                    | `NOT NULL`, по умолчанию `TRUE`       |

`store_id` обязателен на уровне бизнес-правил (`UserService`) для роли `EMPLOYEE` и
не заполняется для `ADMIN`. Пароли хранятся только в виде bcrypt-хеша.

### `stocks` — остаток товара в конкретном магазине

| Поле         | Тип        | Ограничения                                    |
|--------------|------------|--------------------------------------------------|
| `id`         | `INTEGER`  | PK                                              |
| `store_id`   | `INTEGER`  | `NOT NULL`, FK → `stores.id`                    |
| `product_id` | `INTEGER`  | `NOT NULL`, FK → `products.id`                  |
| `quantity`   | `INTEGER`  | `NOT NULL`, по умолчанию `0`                    |

Уникальное ограничение `uq_stock_store_product (store_id, product_id)` гарантирует,
что для одной пары «магазин + товар» существует ровно одна строка остатка.

### `purchases` — поставки (шапка документа)

| Поле             | Тип             | Ограничения                          |
|------------------|-----------------|----------------------------------------|
| `id`             | `INTEGER`       | PK                                    |
| `supplier_id`    | `INTEGER`       | `NOT NULL`, FK → `suppliers.id`       |
| `store_id`       | `INTEGER`       | `NOT NULL`, FK → `stores.id`          |
| `employee_id`    | `INTEGER`       | `NOT NULL`, FK → `users.id`           |
| `purchase_date`  | `TIMESTAMP`     | `NOT NULL`, по умолчанию `now()`      |
| `total_amount`   | `NUMERIC(12,2)` | `NOT NULL`                            |

### `purchase_items` — позиции поставки

| Поле          | Тип             | Ограничения                          |
|---------------|-----------------|----------------------------------------|
| `id`          | `INTEGER`       | PK                                    |
| `purchase_id` | `INTEGER`       | `NOT NULL`, FK → `purchases.id`       |
| `product_id`  | `INTEGER`       | `NOT NULL`, FK → `products.id`        |
| `quantity`    | `INTEGER`       | `NOT NULL`                            |
| `price`       | `NUMERIC(10,2)` | `NOT NULL` (закупочная цена **на момент поставки**) |

### `sales` — продажи (шапка документа)

| Поле           | Тип             | Ограничения                          |
|----------------|-----------------|----------------------------------------|
| `id`           | `INTEGER`       | PK                                    |
| `store_id`     | `INTEGER`       | `NOT NULL`, FK → `stores.id`          |
| `employee_id`  | `INTEGER`       | `NOT NULL`, FK → `users.id`           |
| `sale_date`    | `TIMESTAMP`     | `NOT NULL`, по умолчанию `now()`      |
| `total_amount` | `NUMERIC(12,2)` | `NOT NULL`                            |

### `sale_items` — позиции продажи

| Поле         | Тип             | Ограничения                          |
|--------------|-----------------|----------------------------------------|
| `id`         | `INTEGER`       | PK                                    |
| `sale_id`    | `INTEGER`       | `NOT NULL`, FK → `sales.id`           |
| `product_id` | `INTEGER`       | `NOT NULL`, FK → `products.id`        |
| `quantity`   | `INTEGER`       | `NOT NULL`                            |
| `price`      | `NUMERIC(10,2)` | `NOT NULL` (цена продажи **на момент продажи**) |

`purchase_items.price` и `sale_items.price` намеренно дублируют текущую цену товара
на момент документа: если `products.price` позже изменится, исторические суммы
поставок и продаж останутся корректными (это не избыточность, а разделение
изменяемого справочного значения и неизменяемого исторического факта).

## Связи (внешние ключи)

```
categories 1 ──< products
stores     1 ──< users            (store_id NULL допустим для ADMIN)
stores     1 ──< stocks   >── 1   products
stores     1 ──< purchases
stores     1 ──< sales
suppliers  1 ──< purchases
users      1 ──< purchases (employee_id)
users      1 ──< sales     (employee_id)
purchases  1 ──< purchase_items >── 1 products
sales      1 ──< sale_items     >── 1 products
```

## Почему схема соответствует 3NF

1. **1НФ (атомарность, отсутствие повторяющихся групп).** Каждая колонка хранит
   одно неделимое значение (например, состав поставки/продажи вынесен в отдельные
   таблицы `purchase_items`/`sale_items`, а не хранится списком в одной ячейке).
2. **2НФ (отсутствие частичных зависимостей).** Все таблицы имеют суррогатный
   первичный ключ `id`, поэтому частичная зависимость неключевых атрибутов от части
   составного ключа невозможна в принципе. Единственный составной уникальный ключ —
   `(store_id, product_id)` в `stocks` — не является первичным и служит только
   ограничением уникальности, а `quantity` зависит от обеих частей сразу, не от одной.
3. **3НФ (отсутствие транзитивных зависимостей).** Ни одна таблица не хранит
   атрибут, который зависит от неключевого поля этой же таблицы:
   - название категории **не** дублируется в `products` — только `category_id`;
   - название магазина/сотрудника **не** дублируется в `sales`/`purchases` — только
     `store_id`/`employee_id`;
   - название товара **не** дублируется в `stocks`/`purchase_items`/`sale_items` —
     только `product_id`.
   Единственные «дублирующиеся» числовые значения — `purchase_items.price` и
   `sale_items.price` — не транзитивная зависимость от `products.price`, а
   исторический факт документа (см. пояснение выше); это стандартная и осознанная
   денормализация, характерная для документов складского учёта, а не нарушение 3НФ
   справочных данных.

## Индексы и ограничения

- Первичные ключи (`id`) во всех таблицах индексируются автоматически.
- Уникальные ограничения создают уникальные индексы автоматически:
  `categories.name`, `products.sku`, `users.login`,
  `stocks (store_id, product_id)` (`uq_stock_store_product`).
- Внешние ключи проиндексированы PostgreSQL/SQLAlchemy для ускорения join-ов и
  проверок ссылочной целостности при удалении/обновлении.

## Текстовое описание ER-модели (для построения диаграммы в draw.io)

Нарисуйте 10 прямоугольников-сущностей по списку таблиц выше, в каждом перечислите
поля с пометкой PK/FK, затем проведите связи «один-ко-многим» (стрелка от «1» к «∞»)
по списку связей выше, например: `categories (1) → products (∞)`,
`stores (1) → stocks (∞)`, `products (1) → stocks (∞)`,
`stores (1) → users (∞)`, `suppliers (1) → purchases (∞)`,
`stores (1) → purchases (∞)`, `users (1) → purchases (∞)`,
`purchases (1) → purchase_items (∞)`, `products (1) → purchase_items (∞)`,
`stores (1) → sales (∞)`, `users (1) → sales (∞)`, `sales (1) → sale_items (∞)`,
`products (1) → sale_items (∞)`.

## Миграции (Alembic)

Конфигурация — `alembic.ini` (корень репозитория) и `alembic/env.py`. `env.py`
подключает пакет `client/app`, импортирует все модели из `app.models` (чтобы
`Base.metadata` содержала все таблицы) и строит строку подключения из `.env` через
`app.core.config.get_database_settings()` — отдельного хранения URL БД в
`alembic.ini` нет.

```bash
alembic upgrade head       # применить все миграции
alembic downgrade -1       # откатить последнюю миграцию
alembic revision --autogenerate -m "описание"   # создать новую миграцию по моделям
```

Миграция `0001_initial_schema.py` создаёт все 10 таблиц и явно создаёт/удаляет тип
PostgreSQL `ENUM user_role`, используемый в `users.role` (`CREATE TYPE`/`DROP TYPE`
не привязаны к жизненному циклу таблицы `users` в PostgreSQL, поэтому это сделано
явно и работает при повторных `upgrade`/`downgrade`).

## Начальные данные

`client/app/seed.py` (`python -m app.seed`, см. [README.md](README.md)) создаёт
демонстрационный набор: 2 магазина, 6 категорий, 8 товаров, 2 поставщиков, остатки
на обоих складах и трёх пользователей (1 администратор, 2 сотрудника — по одному на
каждый магазин). Скрипт идемпотентен: при наличии пользователя `admin` он завершает
работу без изменений.
