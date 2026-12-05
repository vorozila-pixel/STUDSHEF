import asyncio
import logging
import re
from pathlib import Path

from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile,
)

from app.config import settings
from app.gemini_service import gemini_service
from app.database import get_user_kitchen, save_user_kitchen
from app.kitchen_catalog import KITCHEN_CATALOG
from app.photo_service import get_food_photo


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)
router = Router()

BASE_DIR = Path(__file__).resolve().parent.parent
WELCOME_BANNER = BASE_DIR / "data" / "welcome_banner.png"

HOME_BUTTON = "🏠 На главную"

# Временный выбор оборудования до сохранения
kitchen_selections: dict[int, set[str]] = {}

# Все предметы каталога
KITCHEN_ITEMS = [
    item
    for category_items in KITCHEN_CATALOG.values()
    for item in category_items
]


main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🥘 Что приготовить?")],
        [KeyboardButton(text="🍳 Моя кухня")],
        [KeyboardButton(text="🧊 Умный холодильник")],
        [KeyboardButton(text="📅 План питания")],
        [KeyboardButton(text="💰 Мой бюджет")],
    ],
    resize_keyboard=True,
    input_field_placeholder="Выбери, чем займёмся...",
)


home_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text=HOME_BUTTON)],
    ],
    resize_keyboard=True,
)


def build_kitchen_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Создаёт клавиатуру выбора кухонного оборудования."""

    selected = kitchen_selections.get(user_id, set())
    keyboard = []

    for index, item in enumerate(KITCHEN_ITEMS):
        mark = "✅ " if item in selected else "▫️ "

        keyboard.append([
            InlineKeyboardButton(
                text=f"{mark}{item}",
                callback_data=f"k:t:{index}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            text="💾 Сохранить кухню",
            callback_data="k:save",
        )
    ])

    keyboard.append([
        InlineKeyboardButton(
            text="🗑 Очистить выбор",
            callback_data="k:clear",
        )
    ])

    keyboard.append([
        InlineKeyboardButton(
            text="🏠 На главную",
            callback_data="k:cancel",
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def build_kitchen_description(user_id: int) -> str:
    """Формирует описание выбранного оборудования."""

    selected = kitchen_selections.get(user_id, set())

    lines = [
        "🍳 МОЯ КУХНЯ",
        "",
        "Отметь оборудование и посуду, которые у тебя есть.",
        "Можно выбрать несколько предметов.",
        "",
    ]

    for category, items in KITCHEN_CATALOG.items():
        lines.append(category)

        for item in items:
            mark = "✅" if item in selected else "▫️"
            lines.append(f"{mark} {item}")

        lines.append("")

    lines.append(
        f"Выбрано предметов: {len(selected)} из {len(KITCHEN_ITEMS)}"
    )
    lines.append("")
    lines.append("Нажми «Сохранить кухню», когда закончишь.")

    return "\n".join(lines)


def extract_photo_search_query(answer: str) -> tuple[str, str]:
    """
    Извлекает английский поисковый запрос для фотографии.
    Служебная строка удаляется из ответа пользователю.
    """

    pattern = r"(?im)^\s*PHOTO_SEARCH\s*:\s*(.+?)\s*$"
    match = re.search(pattern, answer)

    if match:
        query = match.group(1).strip()
        clean_answer = re.sub(pattern, "", answer).strip()
        return query, clean_answer

    # Запасной вариант — первая строка ответа
    lines = [
        line.strip()
        for line in answer.splitlines()
        if line.strip()
    ]

    fallback_query = lines[0] if lines else ""

    return fallback_query, answer.strip()


async def send_recipe_with_photo(
    message: Message,
    answer: str,
) -> None:
    """Ищет фотографию блюда и отправляет её вместе с рецептом."""

    photo_query, clean_answer = extract_photo_search_query(answer)

    photo = None

    if photo_query:
        await message.answer("📷 Ищу фотографию готового блюда...")

        try:
            photo = await asyncio.to_thread(
                get_food_photo,
                photo_query,
            )
        except Exception:
            logger.exception("Ошибка получения фотографии")

    if photo:
        caption = (
            f"🍽 {photo['title']}\n\n"
            f"📸 Автор: {photo['creator']}\n"
            f"Лицензия: {photo['license']}\n"
        )

        if photo.get("source_url"):
            caption += f"Источник: {photo['source_url']}"

        try:
            await message.answer_photo(
                photo=FSInputFile(photo["path"]),
                caption=caption[:1024],
            )
        except Exception:
            logger.exception("Не удалось отправить фотографию в Telegram")
            await message.answer(
                "Не удалось отправить фотографию, "
                "но сам рецепт готов."
            )
    else:
        await message.answer(
            "📷 Подходящую фотографию найти не удалось. "
            "Отправляю рецепт без изображения."
        )

    # Отправляем текст рецепта
    if not clean_answer:
        clean_answer = "Не удалось получить текст рецепта."

    for start in range(0, len(clean_answer), 4000):
        await message.answer(
            clean_answer[start:start + 4000],
            reply_markup=home_menu,
        )


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    """Отправляет текстовое приветствие и кнопку открытия Mini App."""

    welcome_text = (
        "🎓 СТУДШЕФ — твой умный помощник на кухне\n\n"
        "Найди, что приготовить из продуктов, которые уже есть дома. "
        "Получай рецепты с учётом своей кухни, бюджета и предпочтений.\n\n"
        "Планируй питание на неделю, контролируй расходы, "
        "веди учёт продуктов и оборудования.\n\n"
        "Присоединяйся к сообществу студентов, делись идеями "
        "и открывай новые рецепты.\n\n"
        "СТУДШЕФ — всё для студенческой кухни в одном приложении! 🌟"
    )

    start_keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Открыть СТУДШЕФ",
                    callback_data="app:soon",
                )
            ]
        ]
    )

    await message.answer(
        welcome_text,
        reply_markup=start_keyboard,
    )


@router.callback_query(F.data == "app:soon")
async def app_soon_callback_handler(callback: CallbackQuery) -> None:
    """Временный ответ до публикации Telegram Mini App."""

    await callback.answer(
        "СТУДШЕФ Mini App пока готовится. Скоро здесь откроется приложение!",
        show_alert=True,
    )


@router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(
        "СТУДШЕФ поможет организовать питание, "
        "подобрать рецепты и контролировать расходы.\n\n"
        "Выбери раздел в главном меню.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.callback_query(F.data.startswith("k:"))
async def kitchen_callback_handler(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    action = callback.data

    if callback.message is None:
        await callback.answer()
        return

    if action.startswith("k:t:"):
        try:
            index = int(action.split(":")[2])
            item = KITCHEN_ITEMS[index]
        except (ValueError, IndexError):
            await callback.answer("Не удалось определить предмет.")
            return

        selected = kitchen_selections.setdefault(user_id, set())

        if item in selected:
            selected.remove(item)
        else:
            selected.add(item)

        await callback.message.edit_text(
            build_kitchen_description(user_id),
            reply_markup=build_kitchen_keyboard(user_id),
        )

        await callback.answer()
        return

    if action == "k:clear":
        kitchen_selections[user_id] = set()

        await callback.message.edit_text(
            build_kitchen_description(user_id),
            reply_markup=build_kitchen_keyboard(user_id),
        )

        await callback.answer("Выбор очищен")
        return

    if action == "k:save":
        selected = sorted(
            kitchen_selections.get(user_id, set()),
            key=KITCHEN_ITEMS.index,
        )

        save_user_kitchen(user_id, selected)
        kitchen_selections.pop(user_id, None)

        await callback.message.edit_text(
            "✅ ТВОЯ КУХНЯ СОХРАНЕНА!\n\n"
            f"Выбрано предметов: {len(selected)}.\n\n"
            "Теперь я буду учитывать твоё оборудование "
            "при подборе рецептов."
        )

        await callback.message.answer(
            "🏠 Возвращаемся в главное меню.",
            reply_markup=ReplyKeyboardRemove(),
        )

        await callback.answer("Кухня сохранена!")
        return

    if action == "k:cancel":
        kitchen_selections.pop(user_id, None)

        await callback.message.edit_text(
            "Выбор не сохранён. Ты можешь вернуться в раздел "
            "«🍳 Моя кухня» в любое время."
        )

        await callback.message.answer(
            "🏠 Главное меню СТУДШЕФА",
            reply_markup=ReplyKeyboardRemove(),
        )

        await callback.answer()
        return


@router.message()
async def menu_handler(message: Message) -> None:
    text = (message.text or "").strip()

    if text == HOME_BUTTON:
        await message.answer(
            "🏠 Главное меню СТУДШЕФА\n\nВыбери нужный раздел:",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    if text == "🥘 Что приготовить?":
        await message.answer(
            "🥘 ИИ-ПОВАР СТУДШЕФ НА СВЯЗИ!\n\n"
            "Напиши, какие продукты у тебя есть.\n"
            "Например: картофель, яйца, лук.\n\n"
            "Я подберу рецепт с учётом твоей кухни "
            "и постараюсь найти фотографию готового блюда.",
            reply_markup=home_menu,
        )
        return

    if text == "🍳 Моя кухня":
        user_id = message.from_user.id

        kitchen_selections[user_id] = set(
            get_user_kitchen(user_id)
        )

        await message.answer(
            build_kitchen_description(user_id),
            reply_markup=build_kitchen_keyboard(user_id),
        )
        return

    if text == "🧊 Умный холодильник":
        await message.answer(
            "🧊 УМНЫЙ ХОЛОДИЛЬНИК\n\n"
            "Этот раздел подключим следующим этапом.",
            reply_markup=home_menu,
        )
        return

    if text == "📅 План питания":
        await message.answer(
            "📅 ПЛАН ПИТАНИЯ\n\n"
            "Этот раздел подключим следующим этапом.",
            reply_markup=home_menu,
        )
        return

    if text == "💰 Мой бюджет":
        await message.answer(
            "💰 МОЙ БЮДЖЕТ\n\n"
            "Этот раздел подключим следующим этапом.",
            reply_markup=home_menu,
        )
        return

    if not text:
        await message.answer(
            "Напиши, какие продукты у тебя есть, "
            "или воспользуйся кнопкой возврата.",
            reply_markup=home_menu,
        )
        return

    user_id = message.from_user.id
    equipment = get_user_kitchen(user_id)

    if equipment:
        kitchen_info = "\n".join(
            f"- {item}" for item in equipment
        )
    else:
        kitchen_info = (
            "Пользователь пока не указал своё оборудование. "
            "Не предполагай наличие духовки, плиты, "
            "аэрогриля или другой техники без подтверждения."
        )

    await message.answer(
        "⏳ Подбираю рецепт с помощью ИИ-повара..."
    )

    prompt = (
        f"Продукты пользователя: {text}\n\n"
        f"Кухонное оборудование и принадлежности пользователя:\n"
        f"{kitchen_info}\n\n"
        "Предложи один конкретный недорогой студенческий рецепт. "
        "Используй в первую очередь перечисленные продукты. "
        "Обязательно учитывай имеющееся оборудование и посуду. "
        "Не предлагай способы приготовления, требующие техники, "
        "которой нет у пользователя. "
        "Укажи название, количество порций, время приготовления, "
        "ингредиенты с точным количеством и пошаговый рецепт. "
        "Используй обычные куриные яйца, если пользователь не указал другие. "
        "Не добавляй ингредиенты, которых нет в списке, "
        "без явного указания в разделе дополнений. "
        "Если не хватает продуктов, отдельно перечисли дополнения. "
        "Не придумывай точные цены без данных о регионе. "
        "Отвечай дружелюбно, но без лишних вступлений.\n\n"
        "В самом конце добавь отдельную служебную строку "
        "в следующем формате:\n"
        "PHOTO_SEARCH: краткий английский поисковый запрос "
        "для фотографии именно этого готового блюда. "
        "Укажи основные ингредиенты и тип блюда. "
        "Не добавляй эту строку внутрь рецепта."
    )

    answer = await gemini_service.ask(prompt)

    await send_recipe_with_photo(message, answer)


async def main() -> None:
    if not settings.bot_token:
        raise RuntimeError("Не задан BOT_TOKEN. Проверь файл .env.")

    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()
    dp.include_router(router)

    try:
        logger.info("СТУДШЕФ: запуск Telegram-бота с Gemini и фотографиями")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
