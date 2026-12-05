СТУДШЕФ — ТВОЙ УМНЫЙ ПОМОЩНИК НА КУХНЕ

Студенческий кулинарный помощник на базе искусственного интеллекта. Проект объединяет Telegram-бота, Gemini AI, FastAPI и Telegram Mini App.

ОСНОВНЫЕ ВОЗМОЖНОСТИ

1. TELEGRAM-БОТ
- Подбор недорогих рецептов с помощью Gemini AI.
- Учет продуктов пользователя.
- Учет кухонного оборудования и посуды.
- Подбор фотографий готовых блюд.
- Сохранение кухонного оборудования пользователя.

2. BACKEND API
- FastAPI.
- Проверка состояния сервиса: GET /health.
- Документация API: /docs.
- Проверка подлинности Telegram Mini App через POST /api/auth/telegram.
- Раздача веб-интерфейса и статических файлов.

3. TELEGRAM MINI APP
- Главная страница.
- Рецепты.
- ИИ-шеф.
- План питания.
- Профиль пользователя.

Интерфейс подготовлен. Часть пользовательских функций и API-интеграций находится в разработке.

ТЕХНОЛОГИИ

- Python 3.13
- aiogram 3
- FastAPI
- SQLite
- Google Gemini API
- HTML, CSS, JavaScript

СТРУКТУРА ПРОЕКТА

STUDSHEF/
    app/
        config.py
        database.py
        gemini_service.py
        kitchen_catalog.py
        main.py
        photo_service.py
    bot/
        main.py
    data/
        welcome_banner.png
    web/
        assets/
        index.html
        styles.css
    .env.example
    .gitignore
    requirements.txt
    start_api.ps1
    start_bot.ps1

ЛОКАЛЬНЫЙ ЗАПУСК WINDOWS

Создание виртуального окружения:

py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

Создание файла настроек:

Copy-Item .env.example .env

В файле .env необходимо указать:
BOT_TOKEN — токен Telegram-бота.
GEMINI_API_KEY — ключ Gemini API.
GEMINI_MODEL — используемая модель Gemini.

Запуск API:

.\start_api.ps1

Запуск Telegram-бота во втором окне PowerShell:

.\.venv\Scripts\Activate.ps1
.\start_bot.ps1

Локальные адреса:

API: http://127.0.0.1:8000
Проверка: http://127.0.0.1:8000/health
Документация: http://127.0.0.1:8000/docs

БАЗА ДАННЫХ

Используется SQLite.
Локальное расположение: data/studshef.db

В текущей реализации хранится информация о кухонном оборудовании пользователей.

Для облачного размещения необходимо настроить постоянное хранилище данных.

БЕЗОПАСНОСТЬ

- Не публиковать .env.
- Не размещать токены и API-ключи в GitHub.
- Не загружать пользовательские базы данных в репозиторий.
- Для облачного размещения использовать защищенные переменные окружения.

ОБЛАЧНОЕ РАЗМЕЩЕНИЕ

Проект готовится к размещению на Render.

Для подключения Telegram Mini App потребуется публичный HTTPS-адрес и настройка Web App в BotFather.

СТУДШЕФ — ГОТОВЬ. УЧИСЬ. ДЕЛИСЬ.
