# Поэтапное добавление существующего проекта в новый Git-репозиторий.
# Просмотр списка и команд: .\git-commits.ps1
# Создание коммитов:        .\git-commits.ps1 -Apply
# Скрипт не отправляет изменения на GitHub и не изменяет исходный код.
[CmdletBinding()]
param([switch]$Apply)

$ErrorActionPreference = 'Stop'

$commits = @(
    @{
        Message = 'chore: подготовить структуру Python-проекта и зависимости'
        Files = @('.gitignore', 'git-commits.ps1', 'client/requirements.txt',
            'client/app/__init__.py', 'client/app/core/__init__.py',
            'client/app/db/__init__.py', 'client/app/repositories/__init__.py',
            'client/app/services/__init__.py', 'client/app/tools/__init__.py',
            'client/app/ui/__init__.py', 'client/app/ui/dialogs/__init__.py',
            'client/app/ui/widgets/__init__.py', 'client/app/ui/windows/__init__.py')
    }
    @{
        Message = 'docs: добавить задания и макеты пользовательского интерфейса'
        Files = @('Техническое-задание.docx', 'Индивидуальное-Задание.docx',
            'wireframes/wireframes.drawio',
            'wireframes/Рисунок 1 – Окно входа.png',
            'wireframes/Рисунок 2 – Подключение к БД.png',
            'wireframes/Рисунок 3 – Шифрование пароля БД.png',
            'wireframes/Рисунок 4 – Главное окно (администратор).png',
            'wireframes/Рисунок 5 – Главное окно (сотрудник).png',
            'wireframes/Рисунок 6 – Справочник Категории.png',
            'wireframes/Рисунок 7 – Форма товара.png',
            'wireframes/Рисунок 8 – Вкладка Остатки.png',
            'wireframes/Рисунок 9 – Вкладка Продажи.png',
            'wireframes/Рисунок 10 – Форма Новая продажа.png',
            'wireframes/Рисунок 11 – Вкладка Поставки.png',
            'wireframes/Рисунок 12 – Форма Новая поставка.png',
            'wireframes/Рисунок 13 – Диалоговые сообщения.png')
    }
    @{
        Message = 'build: настроить PostgreSQL в Docker и шаблон окружения'
        Files = @('docker-compose.yml', '.env.example')
    }
    @{
        Message = 'feat(db): описать ORM-модели справочников, остатков и документов'
        # Взаимосвязанные модели и их общий __init__ добавляются вместе.
        Files = @('client/app/db/base.py', 'client/app/models/__init__.py',
            'client/app/models/enums.py', 'client/app/models/category.py',
            'client/app/models/product.py', 'client/app/models/store.py',
            'client/app/models/supplier.py', 'client/app/models/user.py',
            'client/app/models/stock.py', 'client/app/models/purchase.py',
            'client/app/models/sale.py')
    }
    @{
        Message = 'feat(core): добавить бизнес-исключения и сообщения об ошибках'
        Files = @('client/app/services/exceptions.py')
    }
    @{
        Message = 'feat(auth): реализовать хеширование и проверку паролей'
        Files = @('client/app/core/security.py')
    }
    @{
        Message = 'feat(security): добавить шифрование секретов через Fernet и DPAPI'
        Files = @('client/app/core/crypto.py')
    }
    @{
        Message = 'feat(db): настроить подключение и транзакционные сессии'
        Files = @('client/app/core/config.py', 'client/app/db/session.py')
    }
    @{
        Message = 'build(db): настроить Alembic и начальную миграцию схемы'
        Files = @('alembic.ini', 'alembic/env.py', 'alembic/script.py.mako',
            'alembic/versions/0001_initial_schema.py')
    }
    @{
        Message = 'feat(security): сохранять профиль подключения и добавить утилиту секретов'
        Files = @('client/app/core/connection_profile.py', 'client/app/tools/db_secret.py')
    }
    @{
        Message = 'feat(db): добавить сервис проверки подключения к PostgreSQL'
        Files = @('client/app/services/connection_service.py')
    }
    @{
        Message = 'feat(repository): добавить базовый репозиторий SQLAlchemy'
        Files = @('client/app/repositories/base.py')
    }
    @{
        Message = 'feat(repository): добавить доступ к категориям и товарам'
        Files = @('client/app/repositories/category_repository.py',
            'client/app/repositories/product_repository.py')
    }
    @{
        Message = 'feat(repository): добавить доступ к магазинам и поставщикам'
        Files = @('client/app/repositories/store_repository.py',
            'client/app/repositories/supplier_repository.py')
    }
    @{
        Message = 'feat(repository): добавить доступ к учетным записям сотрудников'
        Files = @('client/app/repositories/user_repository.py')
    }
    @{
        Message = 'feat(repository): добавить доступ к складским остаткам'
        Files = @('client/app/repositories/stock_repository.py')
    }
    @{
        Message = 'feat(repository): добавить доступ к поставкам и продажам'
        Files = @('client/app/repositories/purchase_repository.py',
            'client/app/repositories/sale_repository.py')
    }
    @{
        Message = 'feat(auth): реализовать вход и разграничение прав пользователей'
        Files = @('client/app/services/auth_service.py', 'client/app/services/permissions.py')
    }
    @{
        Message = 'feat(catalog): реализовать управление категориями товаров'
        Files = @('client/app/services/category_service.py')
    }
    @{
        Message = 'feat(catalog): реализовать поиск и управление товарами'
        Files = @('client/app/services/product_service.py')
    }
    @{
        Message = 'feat(directory): реализовать управление магазинами и поставщиками'
        Files = @('client/app/services/store_service.py', 'client/app/services/supplier_service.py')
    }
    @{
        Message = 'feat(users): реализовать управление сотрудниками'
        Files = @('client/app/services/user_service.py')
    }
    @{
        Message = 'feat(stock): реализовать просмотр остатков с учетом прав доступа'
        Files = @('client/app/services/stock_service.py')
    }
    @{
        Message = 'feat(purchases): реализовать поставки с пополнением остатков'
        Files = @('client/app/services/purchase_service.py')
    }
    @{
        Message = 'feat(sales): реализовать продажи с проверкой и списанием остатков'
        Files = @('client/app/services/sale_service.py')
    }
    @{
        Message = 'feat(audit): добавить модель журнала и функцию записи действий'
        Files = @('client/app/models/audit_log.py', 'client/app/services/audit_service.py')
    }
    @{
        Message = 'feat(seed): добавить заполнение базы демонстрационными данными'
        Files = @('client/app/seed.py')
    }
    @{
        Message = 'feat(ui): добавить поиск в списках и таблицу позиций документов'
        Files = @('client/app/ui/widgets/searchable_combo.py',
            'client/app/ui/widgets/line_items_table.py')
    }
    @{
        Message = 'feat(ui): добавить справочник и форму категории'
        Files = @('client/app/ui/dialogs/category_dialog.py',
            'client/app/ui/widgets/categories_widget.py')
    }
    @{
        Message = 'feat(ui): добавить каталог и форму товара'
        Files = @('client/app/ui/dialogs/product_dialog.py',
            'client/app/ui/widgets/products_widget.py')
    }
    @{
        Message = 'feat(ui): добавить справочники магазинов и поставщиков'
        Files = @('client/app/ui/dialogs/store_dialog.py',
            'client/app/ui/dialogs/supplier_dialog.py',
            'client/app/ui/widgets/stores_widget.py',
            'client/app/ui/widgets/suppliers_widget.py')
    }
    @{
        Message = 'feat(ui): добавить управление учетными записями сотрудников'
        Files = @('client/app/ui/dialogs/user_dialog.py',
            'client/app/ui/widgets/users_widget.py')
    }
    @{
        Message = 'feat(ui): добавить вкладку складских остатков'
        Files = @('client/app/ui/widgets/stocks_widget.py')
    }
    @{
        Message = 'feat(ui): добавить журнал поставок и создание поставки'
        Files = @('client/app/ui/dialogs/purchase_dialog.py',
            'client/app/ui/widgets/purchases_widget.py')
    }
    @{
        Message = 'feat(ui): добавить журнал продаж и оформление продажи'
        Files = @('client/app/ui/dialogs/sale_dialog.py',
            'client/app/ui/widgets/sales_widget.py')
    }
    @{
        Message = 'feat(ui): добавить окна подключения к базе и входа в систему'
        Files = @('client/app/ui/dialogs/db_connection_dialog.py',
            'client/app/ui/windows/login_window.py')
    }
    @{
        Message = 'feat(app): объединить разделы в главном окне и добавить запуск клиента'
        Files = @('client/app/ui/windows/main_window.py', 'client/app/main.py')
    }
    @{
        Message = 'test: добавить проверки авторизации, секретов, прав и товарных операций'
        Files = @('client/tests/__init__.py', 'client/tests/conftest.py',
            'client/tests/test_auth_service.py', 'client/tests/test_db_secret.py',
            'client/tests/test_permissions.py', 'client/tests/test_product_service.py',
            'client/tests/test_purchase_service.py', 'client/tests/test_sale_service.py')
    }
    @{
        Message = 'build: добавить сборку Windows-клиента через PyInstaller'
        Files = @('client/build.ps1', 'client/StationeryStore.spec')
    }
    @{
        Message = 'docs: описать запуск, архитектуру клиента и структуру базы данных'
        Files = @('README.md', 'CLIENT.md', 'DATABASE.md', 'wireframes/db-schema-idef1x.drawio')
    }
)

function Format-ShellArgument([string]$Value) {
    return "'" + $Value.Replace("'", "''") + "'"
}

function Invoke-GitChecked([string[]]$GitArguments) {
    & git @GitArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Git завершился с кодом ${LASTEXITCODE}: git $($GitArguments -join ' ')"
    }
}

Push-Location $PSScriptRoot
try {
    # Проверяем весь план до изменения репозитория.
    $seen = @{}
    foreach ($commit in $commits) {
        foreach ($file in $commit.Files) {
            if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
                throw "В плане указан отсутствующий файл: $file"
            }
            if ($seen.ContainsKey($file)) {
                throw "Файл включен в несколько этапов: $file"
            }
            $seen[$file] = $true
        }
    }

    if ($Apply) {
        if (Test-Path -LiteralPath '.git') {
            throw 'Репозиторий уже существует. Этот сценарий рассчитан на новый репозиторий.'
        }
        Get-Command git -ErrorAction Stop | Out-Null
        # Отсутствие репозитория здесь ожидаемо. В Windows PowerShell 5.1
        # stderr Git иначе может остановить выполнение при Stop.
        $savedPreference = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & git rev-parse --is-inside-work-tree 2>$null | Out-Null
            $insideRepository = $LASTEXITCODE -eq 0
        }
        finally {
            $ErrorActionPreference = $savedPreference
        }
        if ($insideRepository) {
            throw 'Папка находится внутри существующего репозитория. Создание остановлено.'
        }
        $authorName = & git config --get user.name
        $authorEmail = & git config --get user.email
        if ([string]::IsNullOrWhiteSpace($authorName) -or
            [string]::IsNullOrWhiteSpace($authorEmail)) {
            throw 'Сначала настройте git config --global user.name и git config --global user.email.'
        }
        Invoke-GitChecked -GitArguments @('init', '-b', 'main')
    }
    else {
        Write-Output '# Просмотр команд. Для создания коммитов запустите скрипт с -Apply.'
        Write-Output '# Это разбиение готовых файлов по этапам; ранние этапы еще не запускают весь клиент.'
        Write-Output 'git init -b main'
    }

    for ($i = 0; $i -lt $commits.Count; $i++) {
        $commit = $commits[$i]
        Write-Output ''
        Write-Output ('# {0:D2}/{1}: {2}' -f ($i + 1), $commits.Count, $commit.Message)
        if ($Apply) {
            Invoke-GitChecked -GitArguments (@('add', '--') + $commit.Files)
            Invoke-GitChecked -GitArguments @('commit', '-m', $commit.Message)
        }
        else {
            $quotedFiles = ($commit.Files | ForEach-Object { Format-ShellArgument $_ }) -join ' '
            Write-Output "git add -- $quotedFiles"
            Write-Output ('git commit -m ' + (Format-ShellArgument $commit.Message))
        }
    }
    Write-Output ''
    Write-Output ("Всего этапов: {0}; файлов: {1}." -f $commits.Count, $seen.Count)
}
finally {
    Pop-Location
}
