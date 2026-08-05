import asyncio
from openai import AsyncOpenAI
import os
from dotenv import load_dotenv

load_dotenv()

client = AsyncOpenAI(api_key=os.environ.get("API_KEY"))


async def translate_article_to_russian(text: str) -> str:

    prompt = f"Переведи следующий текст на русский язык, сохрани форматирование и структуру:\n\n{text}"

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "Ты профессиональный переводчик с иврита на русский.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    translated_text = response.choices[0].message.content
    return translated_text.strip()


if __name__ == "__main__":
    text = ""
    asyncio.run(translate_article_to_russian(text))
