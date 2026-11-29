# Собирает толстый клиент в единый исполняемый файл Windows (.exe) через PyInstaller.
# Запуск: из PowerShell, находясь в каталоге client/:  .\build.ps1

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

if (-not (Test-Path ".venv")) {
    Write-Host "Виртуальное окружение .venv не найдено. Создаю..."
    python -m venv .venv
}

& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt

# Ключ шифрования пароля БД встраивается в .exe. Без него собранное приложение
# не сможет расшифровать выданный администратором пароль.
if (-not (Test-Path "master.key") -and -not $env:STATIONERY_MASTER_KEY) {
    Write-Host "Не найден ключ шифрования client\master.key."
    Write-Host "Создайте его один раз командой:  .\.venv\Scripts\python.exe -m app.tools.db_secret genkey"
    exit 1
}
& ".\.venv\Scripts\python.exe" -m app.tools.db_secret bake
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& ".\.venv\Scripts\python.exe" -m PyInstaller `
    --noconfirm `
    --onefile `
    --windowed `
    --name StationeryStore `
    --hidden-import app.core._master_key `
    app\main.py

Write-Host ""
Write-Host "Готово: dist\StationeryStore.exe"
Write-Host "Файл .env рядом с .exe не нужен: при первом запуске откроется окно «Подключение к базе данных»."
Write-Host "Зашифрованный пароль БД для этого окна: кнопка «Зашифровать пароль…» в нём же"
Write-Host "или команда  .\.venv\Scripts\python.exe -m app.tools.db_secret encrypt"
