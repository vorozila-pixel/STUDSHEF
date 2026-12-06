
import hashlib
import hmac
import json
import time

from pathlib import Path
from urllib.parse import parse_qsl

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import settings


BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

# Максимальный возраст данных авторизации — 24 часа.
TELEGRAM_AUTH_MAX_AGE = 86400


app = FastAPI(
    title="СТУДШЕФ API",
    description="Backend студенческой кулинарной платформы СТУДШЕФ",
    version="0.4.0",
)

app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


class TelegramAuthRequest(BaseModel):
    init_data: str


def validate_telegram_init_data(init_data: str) -> dict:
    """Проверяет подлинность данных Telegram WebApp."""

    if not settings.bot_token:
        raise HTTPException(
            status_code=503,
            detail="Авторизация временно недоступна.",
        )

    if not init_data or len(init_data) > 10000:
        raise HTTPException(
            status_code=401,
            detail="Некорректные данные авторизации.",
        )

    try:
        pairs = parse_qsl(
            init_data,
            keep_blank_values=True,
            strict_parsing=True,
        )

        data = {}

        for key, value in pairs:
            if key in data:
                raise ValueError("Повторяющийся параметр")
            data[key] = value

        received_hash = data.pop("hash", None)

        if not received_hash:
            raise ValueError("Отсутствует hash")

        if len(received_hash) != 64:
            raise ValueError("Некорректный hash")

        data_check_string = "\n".join(
            f"{key}={value}"
            for key, value in sorted(data.items())
        )

        secret_key = hmac.new(
            key=b"WebAppData",
            msg=settings.bot_token.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()

        calculated_hash = hmac.new(
            key=secret_key,
            msg=data_check_string.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(calculated_hash, received_hash):
            raise ValueError("Подпись не совпадает")

        auth_date = int(data["auth_date"])
        current_time = int(time.time())

        if auth_date > current_time + 60:
            raise ValueError("Дата авторизации находится в будущем")

        if current_time - auth_date > TELEGRAM_AUTH_MAX_AGE:
            raise ValueError("Данные авторизации устарели")

        user = json.loads(data["user"])

        if not isinstance(user, dict):
            raise ValueError("Некорректный профиль")

        user_id = user.get("id")

        if not isinstance(user_id, int) or isinstance(user_id, bool):
            raise ValueError("Некорректный Telegram ID")

        return user

    except HTTPException:
        raise

    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        raise HTTPException(
            status_code=401,
            detail="Не удалось подтвердить авторизацию Telegram.",
        )


@app.get("/health", tags=["Система"])
async def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": "0.4.0",
    }


@app.get("/health/database", tags=["Система"])
async def database_health_check():
    """Проверяет доступность базы данных PostgreSQL."""

    try:
        # Импорт внутри функции: сбой БД не должен мешать запуску API.
        from app.database import get_connection

        with get_connection() as conn:
            conn.execute("SELECT 1")

        return {
            "status": "ok",
            "database": "connected",
        }

    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "database": "unavailable",
            },
        )


@app.get("/", tags=["Система"], include_in_schema=False)
async def home():
    return FileResponse(WEB_DIR / "index.html")


@app.post("/api/auth/telegram", tags=["Авторизация"])
async def telegram_auth(request: TelegramAuthRequest):
    """Проверяет Telegram initData и возвращает профиль пользователя."""

    user = validate_telegram_init_data(request.init_data)

    return {
        "authenticated": True,
        "user": {
            "id": user["id"],
            "first_name": user.get("first_name", ""),
            "last_name": user.get("last_name", ""),
            "username": user.get("username"),
            "language_code": user.get("language_code"),
            "photo_url": user.get("photo_url"),
        },
    }
