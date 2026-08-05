from playwright.async_api import async_playwright
import asyncio
import json
from datetime import datetime
import re

START_URL = "https://www.haaretz.co.il/ty-WRITER/0000017f-da31-dea8-a77f-de73e5240000"


def extract_date_from_url(url):
    """Извлекает дату публикации из URL"""
    date_pattern = r"/(\d{4}-\d{2}-\d{2})/"
    match = re.search(date_pattern, url)
    if match:
        return match.group(1)
    return None


def create_article_structure(url, article_id):
    """Создает структуру данных для статьи"""
    published_at = extract_date_from_url(url)

    return {
        "id": article_id,
        "url": url,
        "title": "",
        "published_at": published_at,
        "text_full": "",
        "text_length": 0,
        "embeddings": {
            "title": [],
            "annotation": [],
            "chunks": [],
            "full_article_mean": [],
        },
        "keywords": [],
        "annotation": "",
    }


def save_to_json(links, filename="assets/articles.json"):
    """Сохраняет ссылки в JSON файл со структурированными данными"""
    articles_data = []

    for idx, link in enumerate(links, start=1):
        article_id = f"article_{idx:06d}"
        article_structure = create_article_structure(link, article_id)
        articles_data.append(article_structure)

    data = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "total_articles": len(links),
            "source": "haaretz.co.il",
        },
        "articles": articles_data,
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\n[✓] Данные сохранены в {filename}")
    return filename


async def scrape_author_articles(start_url):
    """Асинхронно собирает ссылки на статьи"""
    all_links = set()
    browser = None

    try:
        async with async_playwright() as p:
            # Запускаем браузер
            browser = await p.chromium.launch(
                headless=False, args=["--disable-blink-features=AutomationControlled"]
            )

            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            )

            # Блокируем рекламные домены и скрипты
            await context.route(
                "**/*",
                lambda route: (
                    route.abort()
                    if any(
                        ad in route.request.url
                        for ad in [
                            "googleads",
                            "doubleclick",
                            "advertising",
                            "adservice",
                            "ads.",
                            "/ads/",
                            "analytics",
                            "tracker",
                            "facebook.com/tr",
                            "outbrain",
                            "taboola",
                            "popunder",
                            "popup",
                        ]
                    )
                    else route.continue_()
                ),
            )

            page = await context.new_page()

            # Закрываем все попапы автоматически
            page.on("popup", lambda popup: asyncio.create_task(popup.close()))

            # Блокируем window.open
            await page.add_init_script(
                """
                window.open = function() { return null; };
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """
            )

            page.set_default_navigation_timeout(60000)

            print(f"[*] Переход на {start_url}")
            await page.goto(start_url, wait_until="domcontentloaded")

            # Ждем загрузку основного контента
            await asyncio.sleep(3)

            no_new_links_count = 0
            button_not_found_count = 0
            iteration = 0

            while True:
                iteration += 1
                print(f"\n[*] Итерация #{iteration}")

                # Закрываем все модальные окна и оверлеи
                try:
                    await page.evaluate(
                        """
                        () => {
                            // Удаляем оверлеи и модальные окна
                            document.querySelectorAll('[class*="modal"], [class*="overlay"], [class*="popup"], [id*="ad"]').forEach(el => {
                                if (el.style.zIndex > 100) el.remove();
                            });
                            // Восстанавливаем скролл
                            document.body.style.overflow = 'auto';
                        }
                    """
                    )
                except Exception as e:
                    print(f"[!] Ошибка при закрытии модальных окон: {e}")

                # Сбор ссылок
                try:
                    new_links = await page.eval_on_selector_all(
                        "a.larHMv", "elements => elements.map(e => e.href)"
                    )
                except Exception as e:
                    print(f"[!] Ошибка при сборе ссылок: {e}")
                    new_links = []

                previous_count = len(all_links)
                all_links.update(new_links)

                print(
                    f"[*] Найдено ссылок: {len(all_links)} (+{len(all_links) - previous_count} новых)"
                )

                # Если новых ссылок нет - считаем попытки
                if len(all_links) == previous_count:
                    no_new_links_count += 1
                    print(
                        f"[!] Новых ссылок не появилось (попытка {no_new_links_count}/3)"
                    )
                else:
                    no_new_links_count = 0

                # Сначала прокручиваем страницу вниз, чтобы кнопка загрузилась
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)

                # Поиск и клик по кнопке
                button = await page.query_selector("button:has-text('עוד כתבות')")

                if button:
                    button_not_found_count = 0
                    try:
                        # Скроллим к кнопке
                        await page.evaluate(
                            "(button) => button.scrollIntoView({block: 'center'})",
                            button,
                        )
                        await asyncio.sleep(1)

                        # Проверяем видимость кнопки
                        is_visible = await button.is_visible()
                        if is_visible:
                            # Кликаем через JavaScript (обходит перекрытия)
                            await page.evaluate("(button) => button.click()", button)
                            print("[✓] Подгружаем новые статьи...")
                            await asyncio.sleep(3)
                        else:
                            print("[!] Кнопка не видна")
                            button_not_found_count += 1
                    except Exception as e:
                        print(f"[!] Ошибка при клике: {e}")
                        button_not_found_count += 1
                else:
                    print("[!] Кнопки 'עוד כתבות' не найдено")
                    button_not_found_count += 1

                # Выходим только если кнопка не найдена 3 раза подряд И нет новых ссылок 3 раза
                if button_not_found_count >= 3 and no_new_links_count >= 3:
                    print(
                        "\n[*] Парсинг завершен: кнопка не найдена и новых ссылок нет"
                    )
                    break

                # Дополнительная проверка: если прошло много итераций без изменений
                if no_new_links_count >= 5:
                    print("\n[*] Парсинг завершен: долгое время нет новых ссылок")
                    break

    except KeyboardInterrupt:
        print("\n[!] Получен сигнал прерывания (Ctrl+C)")
        print(f"[*] Собрано {len(all_links)} ссылок перед прерыванием")
        raise  # Пробрасываем исключение дальше для обработки в main()
    except Exception as e:
        print(f"\n[!] Произошла ошибка: {e}")
        import traceback

        traceback.print_exc()
    finally:
        # Всегда закрываем браузер
        if browser:
            try:
                await browser.close()
            except:
                pass

    return all_links


async def main():
    """Главная асинхронная функция"""
    all_articles = set()
    architecture_links = []
    interrupted = False

    try:
        print("[*] Начинаем асинхронный парсинг...")
        print("[*] Для остановки нажмите Ctrl+C\n")

        # Если нужно собрать ссылки с одной страницы
        all_articles = await scrape_author_articles(START_URL)

    except KeyboardInterrupt:
        print("\n[!] Программа прервана пользователем (Ctrl+C)")
        interrupted = True
    except Exception as e:
        print(f"\n[!] Критическая ошибка: {e}")
        import traceback

        traceback.print_exc()
    finally:
        # ВСЕГДА сохраняем данные, даже при прерывании
        if all_articles:
            # Фильтруем только статьи по архитектуре
            architecture_links = [
                l
                for l in all_articles
                if l.startswith("https://www.haaretz.co.il/gallery/architecture")
            ]

            print("\n" + "=" * 60)
            if interrupted:
                print(f"[!] Сохраняем частично собранные данные...")
            else:
                print(f"[✓] Парсинг завершен успешно!")
            print(f"[*] Всего найдено ссылок: {len(all_articles)}")
            print(f"[*] Статей по архитектуре: {len(architecture_links)}")
            print("=" * 60)

            # Сохраняем в JSON
            if architecture_links:
                # Сортируем ссылки для стабильного порядка
                architecture_links = sorted(architecture_links)
                filename = save_to_json(architecture_links)

                print(f"\n=== Первые 5 статей по архитектуре ===")
                for i, article in enumerate(architecture_links[:5], 1):
                    date = extract_date_from_url(article)
                    print(f"{i}. {article}")
                    print(f"   Дата публикации: {date if date else 'не найдена'}")

                if len(architecture_links) > 5:
                    print(f"\n... и еще {len(architecture_links) - 5} статей")
            else:
                print("\n[!] Статьи по архитектуре не найдены")
        else:
            print("\n[!] Нет данных для сохранения")


if __name__ == "__main__":
    # Запускаем асинхронную функцию
    asyncio.run(main())
