# СТУДШЕФ — технический каркас

Первый этап: минимальный каркас Telegram-бота, FastAPI и Telegram Mini App.

## Требования
- Windows 10/11
- Python 3.13
- PostgreSQL (для следующих этапов; на первом запуске проверяется доступность API и бота)

## 1. Создать окружение
```powershell
cd C:\STUDSHEF
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 2. Настроить переменные
```powershell
Copy-Item .env.example .env
```
Откройте `.env` и укажите токен Telegram-бота. Токен пока можно оставить пустым, если проверяете только API.

## 3. Запустить API
```powershell
.\start_api.ps1
```
Проверка: http://127.0.0.1:8000/health
Документация API: http://127.0.0.1:8000/docs

## 4. Запустить Telegram-бота
Во втором окне PowerShell:
```powershell
cd C:\STUDSHEF
.\.venv\Scripts\Activate.ps1
.\start_bot.ps1
```

## 5. Mini App
На первом этапе это статическая стартовая страница в `web/`.
Для подключения к Telegram Mini App потребуется HTTPS-домен и настройка Web App в BotFather. Локальный `localhost` не является публичным адресом Mini App.

## Структура
- `app/` — FastAPI и настройки
- `bot/` — Telegram-бот на aiogram 3
- `web/` — начальная страница Mini App
- `.env.example` — пример настроек без секретов

## Важно
- Не отправляйте токен бота в чат и не добавляйте `.env` в архивы/репозиторий.
- Пока не реализованы регистрация пользователей, база данных, ИИ и бизнес-функции. Это каркас для проверки запуска.
