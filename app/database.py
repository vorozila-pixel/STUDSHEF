
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "studshef.db"


def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def init_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_kitchens (
                telegram_id INTEGER PRIMARY KEY,
                equipment TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            )
        """)


def get_user_kitchen(telegram_id: int) -> list[str]:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT equipment
            FROM user_kitchens
            WHERE telegram_id = ?
            """,
            (telegram_id,),
        ).fetchone()

    if row is None:
        return []

    import json
    return json.loads(row["equipment"])


def save_user_kitchen(telegram_id: int, equipment: list[str]) -> None:
    import json

    updated_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO user_kitchens (
                telegram_id,
                equipment,
                updated_at
            )
            VALUES (?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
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
