# ИС сети магазинов канцтоваров

Курсовой проект «Проектирование информационной системы для сети магазинов канцтоваров» —
толстый desktop-клиент для Windows 11, реализующий учёт товаров, остатков, поставок и
продаж в сети магазинов канцелярских товаров.

Подробное описание архитектуры и классов клиента — в [CLIENT.md](CLIENT.md).
Подробное описание структуры базы данных — в [DATABASE.md](DATABASE.md).

## Стек технологий

- Python 3.12+
- PySide6 (Qt для Python) — пользовательский интерфейс
- SQLAlchemy 2.x (современный стиль: `DeclarativeBase`, `Mapped`, `mapped_column`, `select()`)
- PostgreSQL — единственная СУБД
- Alembic — миграции схемы БД
- Docker / Docker Compose — используется **только** для запуска PostgreSQL
- PyInstaller — сборка Windows `.exe`

Приложение — толстый клиент: вся бизнес-логика, валидация и работа с БД выполняются
внутри desktop-приложения. Отдельного backend/API нет:

```
PySide6 (UI) → Service (бизнес-логика) → Repository (запросы) → SQLAlchemy → PostgreSQL
```

## Требования

- Windows 11 (для запуска собранного `.exe`) или любая ОС с Python 3.12+ (для запуска из исходников)
- Python 3.12 или новее
- Docker Desktop (для локального PostgreSQL)

## Структура проекта

```
IS-sale-stationery/
├── client/                    # исходный код толстого клиента
│   ├── app/
│   │   ├── core/               # конфигурация, шифрование параметров БД, хеширование паролей
│   │   ├── tools/              # db_secret: мастер-ключ и шифрование пароля БД
│   │   ├── db/                 # Base, Engine, Session
│   │   ├── models/             # SQLAlchemy-модели (ORM)
│   │   ├── repositories/       # доступ к БД (CRUD, запросы)
│   │   ├── services/           # бизнес-логика, валидация, транзакции
│   │   ├── ui/
│   │   │   ├── windows/        # LoginWindow, MainWindow
│   │   │   ├── dialogs/        # диалоги создания/редактирования
│   │   │   └── widgets/        # вкладки главного окна (таблицы + тулбары)
│   │   ├── seed.py             # наполнение БД тестовыми данными
│   │   └── main.py             # точка входа приложения
│   ├── tests/                  # тесты сервисного слоя (pytest)
│   ├── requirements.txt
│   └── build.ps1               # сборка .exe через PyInstaller
├── alembic/                    # миграции БД
├── docker-compose.yml          # PostgreSQL в Docker
├── .env.example
├── README.md
├── CLIENT.md
└── DATABASE.md
```

## 1. Запуск PostgreSQL

Из корня проекта скопируйте шаблон и задайте в `.env` собственный пароль
владельца базы в `POSTGRES_PASSWORD` и `DATABASE_PASSWORD`.

```powershell
Copy-Item .env.example .env
# после заполнения .env
docker compose up -d
```

Контейнер `stationery-postgres` хранит данные в отдельном томе и публикует порт
`5432` только на `127.0.0.1`. Новая БД использует SCRAM-SHA-256. Для уже созданного
тома переменные и параметры инициализации начинают действовать только при
создании нового кластера. Пароль существующей роли меняется через
`\password stationery` в `psql`. Для PostgreSQL, установленного в Windows,
подставьте его адрес, порт, имя базы и параметры роли владельца в `.env`.

## 2. Настройка `.env`

```env
DATABASE_HOST=127.0.0.1
DATABASE_PORT=5432
DATABASE_NAME=stationery
DATABASE_USER=stationery
DATABASE_PASSWORD=
```

Заполните `DATABASE_PASSWORD` паролем роли владельца. Эти параметры нужны для
Alembic, заполнения тестовыми данными и запуска тестов. `.env` хранится в корне
проекта и исключён из Git.

## 2.1. Подключение клиента к БД и шифрование пароля

Клиент берёт параметры подключения не из `.env`, а из окна **«Подключение к базе
данных»**. Оно открывается при первом запуске или по кнопке «Подключение к БД…»
на окне входа. В поле пароля принимается **только зашифрованный пароль** вида
`enc:v1:…`, обычный пароль отклоняется. Введённые параметры сохраняются в
`%APPDATA%\StationeryStore\connection.dat`, зашифрованными Windows DPAPI
(файл читается только под той же учётной записью Windows).

Порядок действий администратора (один раз):

```powershell
cd client
.venv\Scripts\python.exe -m app.tools.db_secret genkey    # создаёт client\master.key
.\build.ps1                                               # ключ встраивается в .exe
```

В окне подключения укажите роль `stationery_client` и зашифруйте её пароль через
кнопку «Зашифровать пароль…» или команду `python -m app.tools.db_secret encrypt`.
Настройка роли описана в разделе о миграциях.

`master.key` не коммитится и не передаётся сотрудникам. Если его пересоздать,
все выданные ранее зашифрованные пароли перестанут действовать.

## 3. Установка зависимостей и виртуального окружения

```bash
cd client
python -m venv .venv
.venv\Scripts\activate        # PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 4. Применение миграций Alembic

Выполняется из корня репозитория (там лежит `alembic.ini`), с активированным
виртуальным окружением клиента:

```bash
alembic upgrade head
```

Откатить последнюю миграцию:

```bash
alembic downgrade -1
```

После обновления схемы выполните скрипт под администратором PostgreSQL в базе
проекта. Для Docker используется роль `stationery`, для локальной установки
подставьте имя администратора PostgreSQL.

```powershell
psql -h 127.0.0.1 -U stationery -d stationery -f postgres/client_role.sql
psql -h 127.0.0.1 -U stationery -d stationery
```

В открывшемся `psql` задайте пароль роли клиента и разрешите вход.

```sql
SET password_encryption = 'scram-sha-256';
\password stationery_client
ALTER ROLE stationery_client LOGIN;
```

Роль клиента ведёт справочники, поставки, продажи и остатки. Для журнала аудита
ей доступны добавление записей и чтение сгенерированных полей при вставке.
Права на запись в таблицу миграций принадлежат владельцу схемы. Для существующего
кластера проверьте, что соответствующие правила подключения в `pg_hba.conf`
используют `scram-sha-256`.

Миграция с ограничениями проверяет существующие записи и прервётся, если они
нарушают условия. PostgreSQL сообщит имя ограничения. После исправления данных
повторите `alembic upgrade head`.

## 5. Заполнение тестовыми данными

```bash
cd client
python -m app.seed
```

Создаёт 2 магазина, 6 категорий, 8 товаров, 2 поставщиков, остатки на складах и
трёх пользователей. Скрипт безопасен для повторного запуска — если пользователь
`admin` уже существует, наполнение пропускается.

Учебные тестовые учётные данные:

| Логин     | Пароль        | Роль     | Магазин     |
|-----------|---------------|----------|-------------|
| `admin`   | `admin`       | ADMIN    | —           |
| `petrova` | `petrova123`  | EMPLOYEE | Магазин №1  |
| `sidorov` | `sidorov123`  | EMPLOYEE | Магазин №2  |

## 6. Запуск приложения

```bash
cd client
python -m app.main
```

Откроется окно входа, после успешной авторизации — главное окно с набором вкладок,
зависящим от роли пользователя.

## 7. Тесты

Создайте под владельцем отдельную пустую БД `stationery_test`. Примените к ней
миграции, временно подставив её имя в `DATABASE_NAME`, затем запустите pytest из
корня проекта.

```powershell
$env:DATABASE_NAME = "stationery_test"
.\client\.venv\Scripts\python.exe -m alembic upgrade head
Remove-Item Env:DATABASE_NAME
$env:STATIONERY_TEST_DATABASE = "stationery_test"
.\client\.venv\Scripts\python.exe -m pytest client/tests
```

Тесты с базой очищают таблицы перед каждым сценарием. Тестовая база задаётся
отдельной переменной и должна иметь имя с окончанием `_test`. Тесты без
PostgreSQL можно запустить с `-m no_db`.

## 8. Сборка Windows `.exe`

Из PowerShell на Windows:

```powershell
cd client
.\build.ps1
```

Скрипт создаёт (при отсутствии) виртуальное окружение, устанавливает зависимости и
запускает PyInstaller. Результат — `client\dist\StationeryStore.exe`.

Перед сборкой должен существовать `client\master.key` (см. раздел 2.1). Файл `.env`
рядом с `.exe` не нужен: при первом запуске откроется окно подключения. PostgreSQL при этом должен
быть запущен отдельно (например, через `docker compose up -d` в корне проекта) —
сборка `.exe` не включает базу данных, только клиентское приложение.

Запустить вручную, без скрипта:

```bash
cd client
python -m PyInstaller --onefile --windowed --name StationeryStore app/main.py
```
