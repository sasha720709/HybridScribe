from playwright.sync_api import sync_playwright, TimeoutError
import json
import os
import time

COOKIE_FILE = "haaretz_cookies.json"
ARTICLES_FILE = "articles.json"  # Ваш файл со статьями
OUTPUT_FILE = "articles_with_summaries.json"  # Результат с резюме
PROGRESS_FILE = "scraping_progress.json"  # Для сохранения прогресса

url_login1 = "https://login.haaretz.co.il/?htm_source=site&htm_medium=navigation&htm_campaign=login&htm_content=login&_gl=1*1uj8bkc*_gcl_au*NjM1NjUxOTE1LjE3NjM1NTg5NTk"


def save_cookies(context):
    """Сохраняет cookies в файл"""
    cookies = context.cookies()
    with open(COOKIE_FILE, "w", encoding="utf-8") as f:
        json.dump(cookies, f, ensure_ascii=False, indent=2)
    print(f"[✓] Cookies сохранены в {COOKIE_FILE}")


def load_cookies_into_context(context):
    """Загружает cookies из файла в контекст браузера"""
    if not os.path.exists(COOKIE_FILE):
        return False

    try:
        with open(COOKIE_FILE, "r", encoding="utf-8") as f:
            cookies = json.load(f)

        if not cookies:
            print("[!] Файл cookies пуст")
            return False

        context.add_cookies(cookies)
        print(f"[✓] Загружено {len(cookies)} cookies")
        return True
    except Exception as e:
        print(f"[!] Ошибка загрузки cookies: {e}")
        return False


def is_session_valid(page) -> bool:
    """Проверяет валидность сессии"""
    TEST_URL = "https://www.haaretz.co.il/gallery/architecture/2019-01-16/ty-article/0000017f-e524-d804-ad7f-f5fed6350000"

    try:
        print("[*] Проверка валидности сессии...")
        page.goto(TEST_URL, wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)

        # Проверяем наличие элементов paywall
        paywall_selectors = [
            'div[class*="paywall"]',
            'div[class*="subscribe"]',
            'button:has-text("הירשם")',
            'a:has-text("הרשמה")',
            'div:has-text("להמשך קריאה")',
        ]

        for selector in paywall_selectors:
            try:
                if page.locator(selector).count() > 0:
                    print("[!] Обнаружен paywall - сессия недействительна")
                    return False
            except:
                pass

        # Проверяем наличие контента статьи
        try:
            page.wait_for_selector("p.rXoKk", timeout=5000)
            content = page.locator("p.rXoKk").count()

            if content > 0:
                print(f"[✓] Найдено {content} параграфов - сессия действительна")
                return True
            else:
                print("[!] Контент статьи не найден - сессия недействительна")
                return False

        except TimeoutError:
            print("[!] Таймаут при загрузке контента - сессия недействительна")
            return False

    except Exception as e:
        print(f"[!] Ошибка при проверке сессии: {e}")
        return False


def manual_login_and_save_cookies(p):
    """Запускает браузер для ручного входа и сохранения cookies"""
    print("\n" + "=" * 60)
    print("[!] Требуется вход в аккаунт Haaretz")
    print("=" * 60)

    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()

    page.goto(url_login1)

    print("\n📌 ИНСТРУКЦИЯ:")
    print("1. Войдите в свой аккаунт Haaretz")
    print("2. Дождитесь полной загрузки страницы после входа")
    print("3. Нажмите Enter в этой консоли\n")

    input("⏎ Нажмите Enter после успешного входа... ")

    save_cookies(context)
    browser.close()
    print("[✓] Вход выполнен успешно!\n")
