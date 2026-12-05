
import hashlib
import logging
import re
from pathlib import Path

import requests


logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
PHOTO_DIR = BASE_DIR / "data" / "food_photos"

OPENVERSE_URL = "https://api.openverse.org/v1/images/"

ALLOWED_LICENSES = {
    "by",
    "by-sa",
    "cc0",
    "pdm",
}

HEADERS = {
    "User-Agent": "STUDSHEF/1.0"
}

MAX_PHOTO_CANDIDATES = 10


def normalize_words(value: str) -> set[str]:
    """Выделяет слова для оценки релевантности."""

    return set(
        re.findall(r"[a-zA-Zа-яА-ЯёЁ]+", (value or "").lower())
    )


def build_search_queries(query: str) -> list[str]:
    """Создаёт последовательность поисковых запросов."""

    queries = []

    if query and query.strip():
        queries.append(query.strip())

    queries.extend([
        "potato cheese",
        "baked potatoes",
        "potato egg",
    ])

    return list(dict.fromkeys(queries))


def search_food_photo(query: str) -> list[dict]:
    """Ищет несколько фотографий по основному и запасным запросам."""

    if not query or not query.strip():
        return []

    queries = build_search_queries(query)

    ignored_words = {
        "with", "and", "the", "for", "from",
        "in", "on", "of", "a", "an",
    }

    candidates = {}
    
    for search_query in queries:
        try:
            logger.info(
                "Поиск фотографии через Openverse: %s",
                search_query,
            )

            response = requests.get(
                OPENVERSE_URL,
                params={
                    "q": search_query,
                    "page_size": 20,
                    "license_type": "commercial",
                },
                headers=HEADERS,
                timeout=30,
            )

            response.raise_for_status()

            results = response.json().get("results", [])

            query_words = normalize_words(search_query)
            query_words -= ignored_words

            for item in results:
                license_code = (
                    item.get("license") or ""
                ).lower()

                if license_code not in ALLOWED_LICENSES:
                    continue

                image_url = item.get("url")

                if not image_url:
                    continue

                title = item.get("title") or ""
                description = item.get("description") or ""

                searchable_text = f"{title} {description}"
                result_words = normalize_words(searchable_text)

                score = len(query_words & result_words)

                if score <= 0:
                    continue

                existing = candidates.get(image_url)

                if existing is None or score > existing[0]:
                    candidates[image_url] = (score, item)

            logger.info(
                "Поиск завершён: %s. Всего кандидатов: %s",
                search_query,
                len(candidates),
            )

        except Exception:
            logger.exception(
                "Ошибка поиска по запросу: %s",
                search_query,
            )

    if not candidates:
        logger.warning(
            "Фотографии не найдены ни по одному запросу: %s",
            query,
        )
        return []

    sorted_candidates = sorted(
        candidates.values(),
        key=lambda candidate: candidate[0],
        reverse=True,
    )

    result = [
        item
        for score, item in sorted_candidates[:MAX_PHOTO_CANDIDATES]
    ]

    logger.info(
        "Подготовлено фотографий для загрузки: %s",
        len(result),
    )

    return result


def download_food_photo(item: dict) -> dict | None:
    """Скачивает фотографию и сохраняет сведения об авторе."""

    try:
        PHOTO_DIR.mkdir(parents=True, exist_ok=True)

        image_url = item.get("url")

        if not image_url:
            return None

        logger.info(
            "Пробую загрузить фотографию: %s",
            item.get("title") or image_url,
        )

        response = requests.get(
            image_url,
            timeout=30,
            headers=HEADERS,
        )

        response.raise_for_status()

        content_type = (
            response.headers.get("Content-Type", "")
            .split(";")[0]
            .lower()
        )

        extensions = {
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
        }

        extension = extensions.get(content_type)

        if not extension:
            logger.warning(
                "Неподдерживаемый формат изображения: %s",
                content_type,
            )
            return None

        if len(response.content) > 8 * 1024 * 1024:
            logger.warning("Фотография превышает 8 МБ")
            return None

        if not response.content.startswith(
            (
                b"\xff\xd8\xff",
                b"\x89PNG\r\n\x1a\n",
                b"RIFF",
            )
        ):
            logger.warning(
                "Загруженный файл не является изображением"
            )
            return None

        filename = hashlib.sha256(
            image_url.encode("utf-8")
        ).hexdigest()[:20] + extension

        image_path = PHOTO_DIR / filename
        image_path.write_bytes(response.content)

        logger.info(
            "Фотография успешно загружена: %s",
            image_path,
        )

        return {
            "path": image_path,
            "title": item.get("title") or "Фотография блюда",
            "creator": item.get("creator") or "Автор не указан",
            "license": item.get("license") or "Не указана",
            "license_url": item.get("license_url") or "",
            "source_url": item.get("foreign_landing_url") or "",
        }

    except requests.exceptions.HTTPError as error:
        status_code = (
            error.response.status_code
            if error.response is not None
            else "неизвестен"
        )

        logger.warning(
            "Сервер фотографии вернул HTTP %s. Пропускаю вариант: %s",
            status_code,
            item.get("title") or item.get("url"),
        )
        return None

    except Exception:
        logger.exception(
            "Ошибка загрузки фотографии: %s",
            item.get("title") or item.get("url"),
        )
        return None


def get_food_photo(query: str) -> dict | None:
    """Ищет и последовательно скачивает фотографии блюда."""

    candidates = search_food_photo(query)

    if not candidates:
        return None

    for number, item in enumerate(candidates, start=1):
        logger.info(
            "Загрузка фотографии: вариант %s из %s",
            number,
            len(candidates),
        )

        photo = download_food_photo(item)

        if photo is not None:
            logger.info(
                "Подходящая фотография загружена: %s",
                photo["title"],
            )
            return photo

    logger.warning(
        "Не удалось загрузить ни одну фотографию. Запрос: %s",
        query,
    )

    return None
