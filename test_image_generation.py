
from pathlib import Path

from google import genai
from google.genai import types

from app.config import settings


client = genai.Client(api_key=settings.gemini_api_key)

prompt = (
    "Photorealistic professional food photography of "
    "potato boats stuffed with chicken eggs and melted cheese. "
    "Golden crispy potatoes, appetizing melted cheese, "
    "served on a simple ceramic plate. Natural daylight, "
    "realistic food texture, close-up, no text, no watermark."
)

print("Запрашиваю генерацию фотографии...")

response = client.models.generate_content(
    model="gemini-3.1-flash-image",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_modalities=["TEXT", "IMAGE"],
    ),
)

output_dir = Path("data")
output_dir.mkdir(exist_ok=True)

image_saved = False

for candidate in response.candidates or []:
    for part in candidate.content.parts:
        if part.inline_data:
            mime_type = part.inline_data.mime_type or "image/png"
            extension = "jpg" if "jpeg" in mime_type else "png"

            image_path = output_dir / f"test_food_image.{extension}"
            image_path.write_bytes(part.inline_data.data)

            print(f"Фотография сохранена: {image_path}")
            print(f"Формат: {mime_type}")
            image_saved = True
            break

if not image_saved:
    print("Изображение не получено.")
    print(response.text or "Модель не вернула текстовый ответ.")
