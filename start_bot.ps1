$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    throw "Не найдено виртуальное окружение. Сначала выполните команды из README.md."
}
& ".venv\Scripts\python.exe" -m bot.main
