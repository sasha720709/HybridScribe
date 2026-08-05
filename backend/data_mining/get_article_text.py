import asyncio
import json
import os
from bs4 import BeautifulSoup
from datetime import datetime
import httpx
from typing import Optional, Dict, List
from openai import AsyncOpenAI
from dotenv import load_dotenv

from .translate import translate_article_to_russian

load_dotenv()

COOKIE_FILE = "assets/haaretz_cookies.json"
ARTICLES_FILE = "assets/articles.json"
OUTPUT_FILE = "assets/articles_with_content.json"
PROGRESS_FILE = "assets/scraping_progress.json"

# Конфигурация для параллельных запросов
MAX_CONCURRENT_REQUESTS = 5
MAX_CONCURRENT_TRANSLATIONS = 3  # Ограничение для API OpenAI
REQUEST_TIMEOUT = 30.0

# Инициализация OpenAI клиента
openai_client = AsyncOpenAI(api_key=os.environ.get("API_KEY"))


class ArticleTranslator:
    """Класс для перевода текстов статей"""

    def __init__(self):
        self.semaphore = asyncio.Semaphore(MAX_CONCURRENT_TRANSLATIONS)

    async def translate_long_text(self, text: str, max_chunk_size: int = 3000) -> str:
        """
        Переводит длинный текст по частям для обхода ограничений API

        Args:
            text: длинный текст для перевода
            max_chunk_size: максимальный размер чанка в символах
        """
        if not text or len(text) <= max_chunk_size:
            return await self.translate_text(text, "text")

        # Разбиваем текст на части по абзацам
        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = []
        current_size = 0

        for paragraph in paragraphs:
            paragraph_size = len(paragraph)

            # Если один абзац слишком большой, разбиваем его по предложениям
            if paragraph_size > max_chunk_size:
                sentences = paragraph.split(". ")
                for sentence in sentences:
                    if current_size + len(sentence) > max_chunk_size and current_chunk:
                        chunks.append("\n\n".join(current_chunk))
                        current_chunk = []
                        current_size = 0
                    current_chunk.append(sentence)
                    current_size += len(sentence)
            else:
                if current_size + paragraph_size > max_chunk_size and current_chunk:
                    chunks.append("\n\n".join(current_chunk))
                    current_chunk = []
                    current_size = 0
                current_chunk.append(paragraph)
                current_size += paragraph_size

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        print(f"    [📦] Текст разбит на {len(chunks)} частей для перевода")

        translated_chunks = await asyncio.gather(
            *[translate_article_to_russian(chunk) for chunk in chunks]
        )

        # Объединяем переведенные части
        full_translation = "\n\n".join(translated_chunks)
        print(
            f"    [✓] Перевод длинного текста завершен ({len(full_translation)} символов)"
        )

        return full_translation


class ArticleScraper:
    """Асинхронный скрапер статей с использованием httpx"""

    def __init__(self):
        self.cookies = self.load_cookies()
        self.translator = ArticleTranslator()
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "he,en-US;q=0.7,en;q=0.3",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Cache-Control": "max-age=0",
        }

    def load_cookies(self) -> Dict:
        if not os.path.exists(COOKIE_FILE):
            print(f"[!] Файл {COOKIE_FILE} не найден!")
            print("[!] Необходимо сначала выполнить авторизацию через Playwright")
            return {}

        with open(COOKIE_FILE, "r", encoding="utf-8") as f:
            cookies_list = json.load(f)

        # Конвертируем из формата Playwright в dict для httpx
        cookies_dict = {cookie["name"]: cookie["value"] for cookie in cookies_list}
        print(f"[✓] Загружено {len(cookies_dict)} cookies")
        return cookies_dict

    def extract_article_content(self, html: str) -> Dict[str, any]:
        """Извлекает контент статьи из HTML"""
        soup = BeautifulSoup(html, "html.parser")
        result = {"title": "", "text_full": "", "text_length": 0, "annotation": ""}

        # === ИЗВЛЕЧЕНИЕ ЗАГОЛОВКА ===
        title_selectors = [
            "h1.hkJYRR.hrxgzD.dxHCgR.iRzmoj.fbzjyL.jgBLSx.bunXmc.gXDyal",
            "h1.rXoKk.jPzznp.fZaQDI.daqsj.cPgKMf.bCRdWN.cMRluo.dDqkCM.gyyRLY.WmUvc.hZafCz.jHkVSC",
            "h1",
        ]

        for selector in title_selectors:
            title_element = soup.select_one(selector)
            if title_element:
                result["title"] = title_element.get_text(strip=True)
                print(f"    [📰] Заголовок найден: {result['title'][:60]}...")
                break

        if not result["title"]:
            print(f"    [!] Заголовок не найден")

        # === ИЗВЛЕЧЕНИЕ АННОТАЦИИ ===
        annotation_element = soup.select_one(
            "p.iLdtFu.cgtMrY.iGMVTC.eTPEjn.dGDAum.dRpeUM.btpEKr.fwGdAu.ftzwLP.gQbGXa.iIOjZf.bzSBsN.gufAGz.kLCXKO.eKmUBZ.article-subtitle"
        )
        if annotation_element:
            result["annotation"] = annotation_element.get_text(strip=True)
            print(f"    [📋] Аннотация найдена: {len(result['annotation'])} символов")
        else:
            annotation_element = soup.select_one("p.article-subtitle")
            if annotation_element:
                result["annotation"] = annotation_element.get_text(strip=True)
                print(
                    f"    [📋] Аннотация найдена (альт.): {len(result['annotation'])} символов"
                )
            else:
                print(f"    [!] Аннотация не найдена")

        # === ИЗВЛЕЧЕНИЕ ОСНОВНОГО ТЕКСТА ===
        text_selectors = [
            "p.rXoKk",
            "p.rx.td.jw.te.tf.tg.th.ti",
        ]

        paragraphs = []
        for selector in text_selectors:
            paragraphs = soup.select(selector)
            if paragraphs and len(paragraphs) > 0:
                filtered_paragraphs = [
                    p
                    for p in paragraphs
                    if "article-subtitle" not in " ".join(p.get("class", []))
                ]

                if filtered_paragraphs:
                    result["text_full"] = "\n\n".join(
                        p.get_text(strip=True) for p in filtered_paragraphs
                    )
                    result["text_length"] = len(result["text_full"])
                    print(
                        f"    [📝] Текст извлечён: {len(filtered_paragraphs)} параграфов, {result['text_length']} символов"
                    )
                    break

        if not result["text_full"]:
            print(f"    [!] Текст статьи не найден")

        return result

    async def translate_article_content(
        self, content: Dict, keywords: List[str]
    ) -> Dict:
        """Переводит все поля статьи на русский язык"""
        print(f"    [🔄] Начинаем перевод...")

        translated = {}

        # Переводим параллельно все короткие поля
        title_task = self.translator.translate_text(content["title"], "title")
        annotation_task = self.translator.translate_text(
            content["annotation"], "annotation"
        )
        keywords_task = self.translator.translate_keywords(keywords)

        # Для длинного текста используем специальный метод
        text_task = self.translator.translate_long_text(content["text_full"])

        # Ждем завершения всех переводов
        (
            translated["title"],
            translated["annotation"],
            translated["keywords"],
            translated["text_full"],
        ) = await asyncio.gather(title_task, annotation_task, keywords_task, text_task)

        translated["text_length"] = len(translated["text_full"])

        print(f"    [✓] Перевод завершен")
        print(f"    [📰] Заголовок (RU): {translated['title'][:60]}...")
        print(f"    [📝] Текст (RU): {translated['text_length']} символов")

        return translated

    def normalize_article_structure(self, article: Dict) -> Dict:
        """Приводит структуру статьи к упрощенному формату"""
        normalized = {
            "id": article.get("id", ""),
            "url": article.get("url", ""),
            "title": article.get("title", ""),
            "published_at": article.get("published_at", ""),
            "text_full": article.get("text_full", ""),
            "text_length": article.get("text_length", 0),
            "embeddings": {
                "title": article.get("embeddings", {}).get("title", []),
                "annotation": article.get("embeddings", {}).get("annotation", []),
                "chunks": article.get("embeddings", {}).get("chunks", []),
            },
            "keywords": article.get("keywords", []),
            "annotation": article.get("annotation", ""),
        }

        if "error" in article:
            normalized["error"] = article["error"]

        if "scraped_at" in article:
            normalized["scraped_at"] = article["scraped_at"]

        if "translated_at" in article:
            normalized["translated_at"] = article["translated_at"]

        return normalized

    async def fetch_article(
        self, client: httpx.AsyncClient, article: Dict, index: int, total: int
    ) -> Dict:
        """Асинхронно загружает, обрабатывает и переводит статью"""
        url = article.get("url")
        article_id = article.get("id")

        print(f"\n[{index}/{total}] Обработка: {article_id}")
        print(f"    URL: {url}")

        try:
            response = await client.get(
                url, timeout=REQUEST_TIMEOUT, follow_redirects=True
            )

            if response.status_code == 200:
                content = self.extract_article_content(response.text)

                if content["text_full"]:
                    # Получаем существующие ключевые слова
                    keywords = article.get("keywords", [])
                    if isinstance(keywords, dict):
                        keywords = keywords.get("body", [])

                    # Переводим весь контент
                    translated = await self.translate_article_content(content, keywords)

                    # Обновляем данные статьи переведенными данными
                    article["title"] = translated["title"]
                    article["text_full"] = translated["text_full"]
                    article["text_length"] = translated["text_length"]
                    article["annotation"] = translated["annotation"]
                    article["keywords"] = translated["keywords"]
                    article["scraped_at"] = datetime.now().isoformat()
                    article["translated_at"] = datetime.now().isoformat()

                    print(f"    [✓] Успешно обработано и переведено")
                    return {"status": "success", "article": article}
                else:
                    article["error"] = "No text content found"
                    print(f"    [!] Контент не найден")
                    return {"status": "failed", "article": article}

            elif response.status_code == 403:
                article["error"] = (
                    "Access denied (403) - возможно требуется обновить cookies"
                )
                print(f"    [✗] Доступ запрещен (403)")
                return {"status": "failed", "article": article}

            elif response.status_code == 401:
                article["error"] = "Unauthorized (401) - требуется авторизация"
                print(f"    [✗] Не авторизован (401)")
                return {"status": "failed", "article": article}

            else:
                article["error"] = f"HTTP {response.status_code}"
                print(f"    [✗] HTTP ошибка: {response.status_code}")
                return {"status": "failed", "article": article}

        except httpx.TimeoutException:
            article["error"] = "Request timeout"
            print(f"    [✗] Таймаут запроса")
            return {"status": "failed", "article": article}

        except Exception as e:
            article["error"] = str(e)
            print(f"    [✗] Ошибка: {e}")
            return {"status": "failed", "article": article}

    async def process_articles_batch(
        self, articles: List[Dict], start_index: int = 0
    ) -> Dict:
        """Асинхронно обрабатывает список статей с ограничением параллельных запросов"""
        total = len(articles)
        success_count = 0
        failed_count = 0
        interrupted = False

        async with httpx.AsyncClient(
            cookies=self.cookies, headers=self.headers, timeout=REQUEST_TIMEOUT
        ) as client:

            semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

            async def fetch_with_semaphore(article, index):
                async with semaphore:
                    return await self.fetch_article(client, article, index + 1, total)

            # Обрабатываем статьи батчами для периодического сохранения
            batch_size = 5  # Уменьшаем размер батча из-за перевода

            for batch_start in range(start_index, total, batch_size):
                if interrupted:
                    break

                batch_end = min(batch_start + batch_size, total)
                batch = articles[batch_start:batch_end]

                print(f"\n{'='*60}")
                print(
                    f"Обработка батча: статьи {batch_start + 1}-{batch_end} из {total}"
                )
                print(f"{'='*60}")

                tasks = [
                    fetch_with_semaphore(article, batch_start + i)
                    for i, article in enumerate(batch)
                ]

                try:
                    results = await asyncio.gather(*tasks, return_exceptions=True)

                    for result in results:
                        if isinstance(result, dict):
                            if result["status"] == "success":
                                success_count += 1
                            else:
                                failed_count += 1
                        else:
                            failed_count += 1

                    # Сохраняем после каждого батча
                    save_progress({"last_index": batch_end, "processed": batch_end})

                    print(
                        f"\n[💾] Батч обработан: успешно {success_count}, ошибок {failed_count}"
                    )

                    if batch_end < total:
                        await asyncio.sleep(
                            2
                        )  # Увеличиваем паузу из-за API ограничений

                except asyncio.CancelledError:
                    print(f"\n[!] Получен сигнал прерывания во время обработки батча")
                    interrupted = True
                    # Сохраняем текущий прогресс
                    save_progress({"last_index": batch_start, "processed": batch_start})
                    break

        return {
            "success": success_count,
            "failed": failed_count,
            "total": total,
            "interrupted": interrupted,
        }


def load_articles() -> Optional[Dict]:
    """Загружает статьи из JSON файла"""
    if not os.path.exists(ARTICLES_FILE):
        print(f"[✗] Файл {ARTICLES_FILE} не найден!")
        return None

    with open(ARTICLES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_results(data: Dict, force=False):
    """Сохраняет результаты в JSON"""
    # Создаем временный файл для безопасного сохранения
    temp_file = OUTPUT_FILE + ".tmp"

    try:
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Атомарно перемещаем временный файл
        if os.path.exists(OUTPUT_FILE) and not force:
            # Создаем бэкап предыдущей версии
            backup_file = (
                OUTPUT_FILE + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )
            os.rename(OUTPUT_FILE, backup_file)
            print(f"[💾] Создан бэкап: {backup_file}")

        os.rename(temp_file, OUTPUT_FILE)
        print(f"[💾] Результаты сохранены в {OUTPUT_FILE}")
    except Exception as e:
        print(f"[✗] Ошибка при сохранении: {e}")
        if os.path.exists(temp_file):
            os.remove(temp_file)


def load_progress() -> Dict:
    """Загружает прогресс обработки"""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"last_index": 0, "processed": 0}


def save_progress(progress: Dict):
    """Сохраняет прогресс обработки"""
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def check_article_processed(article: Dict) -> bool:
    """Проверяет, была ли статья уже обработана"""
    # Статья считается обработанной, если у неё есть переведенный текст
    return article.get("text_full", "") != "" and article.get("translated_at", "") != ""


async def main():
    """Главная функция"""
    print("\n" + "=" * 60)
    print("АСИНХРОННЫЙ ПАРСЕР И ПЕРЕВОДЧИК СТАТЕЙ HAARETZ")
    print("=" * 60)

    articles_data = load_articles()
    if not articles_data:
        return

    articles = articles_data.get("articles", [])
    total = len(articles)

    print(f"\nВсего статей в файле: {total}")

    # Проверяем, сколько статей уже обработано
    processed_articles = [a for a in articles if check_article_processed(a)]
    unprocessed_count = total - len(processed_articles)

    print(f"Уже обработано: {len(processed_articles)}")
    print(f"Требует обработки: {unprocessed_count}")

    if unprocessed_count == 0:
        print("\n[✓] Все статьи уже обработаны!")
        user_input = input("Обработать заново? (y/n): ")
        if user_input.lower() != "y":
            return
        start_index = 0
    else:
        progress = load_progress()
        start_index = progress.get("last_index", 0)

        if start_index > 0:
            print(
                f"\n[i] Найден сохранённый прогресс: остановлено на индексе {start_index}"
            )
            user_input = input("Продолжить с места остановки? (y/n): ")
            if user_input.lower() != "y":
                start_index = 0
                # Сбрасываем прогресс
                save_progress({"last_index": 0, "processed": 0})

    scraper = ArticleScraper()

    if not scraper.cookies:
        print("\n[✗] Не удалось загрузить cookies!")
        print("[!] Выполните авторизацию с помощью скрипта с Playwright")
        return

    print(f"\n[*] Начинаем обработку с индекса {start_index}")
    print(f"[*] Параллельных запросов: {MAX_CONCURRENT_REQUESTS}")
    print(f"[*] Параллельных переводов: {MAX_CONCURRENT_TRANSLATIONS}")
    print(f"[*] Таймаут запроса: {REQUEST_TIMEOUT}s")
    print(f"[*] Для остановки нажмите Ctrl+C\n")

    stats = None

    try:
        stats = await scraper.process_articles_batch(articles, start_index)

        print("\n[*] Нормализация структуры данных...")
        normalized_articles = [
            scraper.normalize_article_structure(article) for article in articles
        ]

        articles_data["articles"] = normalized_articles
        articles_data["processing_completed_at"] = datetime.now().isoformat()
        save_results(articles_data)

        print("\n" + "=" * 60)
        print("=== ИТОГОВАЯ СТАТИСТИКА ===")
        print("=" * 60)
        print(f"Успешно обработано: {stats['success']}")
        print(f"Ошибок: {stats['failed']}")
        print(f"Всего: {stats['total']}")
        if stats["total"] > 0:
            print(f"Процент успеха: {stats['success']/stats['total']*100:.1f}%")
        print("=" * 60)

    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("[!] ПРЕРВАНО ПОЛЬЗОВАТЕЛЕМ")
        print("=" * 60)
        print("[*] Сохраняем текущий прогресс...")

        # Нормализуем и сохраняем то, что успели обработать
        normalized_articles = [
            scraper.normalize_article_structure(article) for article in articles
        ]
        articles_data["articles"] = normalized_articles
        articles_data["last_interrupted_at"] = datetime.now().isoformat()

        save_results(articles_data, force=True)

        # Показываем статистику на момент прерывания
        if stats:
            print(f"\n[i] Обработано до прерывания: {stats['success']} статей")

        progress = load_progress()
        print(f"[i] Сохранен прогресс на индексе: {progress['last_index']}")
        print("[✓] Данные сохранены. Можно продолжить позже с места остановки.")

    except Exception as e:
        print(f"\n[✗] Критическая ошибка: {e}")
        # Даже при ошибке пытаемся сохранить прогресс
        try:
            normalized_articles = [
                scraper.normalize_article_structure(article) for article in articles
            ]
            articles_data["articles"] = normalized_articles
            save_results(articles_data, force=True)
            print("[✓] Аварийное сохранение выполнено")
        except:
            print("[✗] Не удалось выполнить аварийное сохранение")

    print("\n[✓] Скрипт завершён")


if __name__ == "__main__":
    asyncio.run(main())
