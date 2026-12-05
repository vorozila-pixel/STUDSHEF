
import asyncio
import logging

from google import genai
from google.genai import types

from app.config import settings


logger = logging.getLogger(__name__)


class GeminiService:
    def __init__(self):
        if not settings.gemini_api_key:
            raise RuntimeError("Не задан GEMINI_API_KEY в файле .env")

        self.client = genai.Client(
            api_key=settings.gemini_api_key
        )
        self.model = settings.gemini_model

    async def ask(self, prompt: str) -> str:
        if not prompt or not prompt.strip():
            return "Напиши, что ты хочешь узнать или приготовить."

        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        "Ты СТУДШЕФ — дружелюбный студенческий "
                        "помощник и ИИ-повар. Отвечай на русском языке. "
                        "Предлагай доступные, вкусные и недорогие блюда. "
                        "Учитывай бюджет и продукты пользователя. "
                        "Рецепты объясняй простыми пошаговыми инструкциями."
                    ),
                    temperature=0.7,
                ),
            )

            result = response.text

            if not result:
                return "Не удалось получить ответ. Попробуй задать вопрос иначе."

            return result.strip()

        except Exception:
            logger.exception("Ошибка обращения к Gemini API")
            return (
                "Сейчас не удалось связаться с ИИ-поваром. "
                "Попробуй немного позже."
            )


gemini_service = GeminiService()
