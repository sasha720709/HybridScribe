from thefuzz import fuzz

TRASH_TEMPLATE = "Новости, сообщения из страны и мира - новости и информация в газете Гаарец. Эксклюзивы, статьи, комментарии и глубокие расследования на качественном сайте в Израиле© Все права защищены издательством газеты Гаарец Ltd."


def clean_fuzzy(text: str) -> str:
    tail = text[-220:]

    if fuzz.partial_ratio(tail, TRASH_TEMPLATE) > 80:
        return text[: text.rfind("Новости")].strip()
