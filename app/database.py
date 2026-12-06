import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row

from app.config import settings


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "studshef.db"


@contextmanager
def get_connection():
    database_url = settings.database_url.strip()

    if database_url:
        connection = psycopg.connect(
            database_url,
            row_factory=dict_row,
        )
    else:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(DB_PATH)
        connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_database():
    if settings.database_url.strip():
        telegram_id_type = "BIGINT"
    else:
        telegram_id_type = "INTEGER"

    with get_connection() as connection:
        connection.execute(
            f"""
            CREATE TABLE IF NOT EXISTS user_kitchens (
                telegram_id {telegram_id_type} PRIMARY KEY,
                equipment TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            )
            """
        )


def get_user_kitchen(telegram_id: int) -> list[str]:
    if settings.database_url.strip():
        placeholder = "%s"
    else:
        placeholder = "?"

    with get_connection() as connection:
        row = connection.execute(
            f"""
            SELECT equipment
            FROM user_kitchens
            WHERE telegram_id = {placeholder}
            """,
            (telegram_id,),
        ).fetchone()

    if row is None:
        return []

    return json.loads(row["equipment"])


def save_user_kitchen(
    telegram_id: int,
    equipment: list[str],
) -> None:
    updated_at = datetime.now(timezone.utc).isoformat()

    if settings.database_url.strip():
        placeholder = "%s"
    else:
        placeholder = "?"

    with get_connection() as connection:
        connection.execute(
            f"""
            INSERT INTO user_kitchens (
                telegram_id,
                equipment,
                updated_at
            )
            VALUES ({placeholder}, {placeholder}, {placeholder})
            ON CONFLICT (telegram_id) DO UPDATE SET
                equipment = excluded.equipment,
                updated_at = excluded.updated_at
            """,
            (
                telegram_id,
                json.dumps(equipment, ensure_ascii=False),
                updated_at,
            ),
        )


init_database()
