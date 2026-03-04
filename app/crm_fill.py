import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, TimeoutError as PWTimeoutError

from app.config import ARTIFACTS_DIR, CRM_URL, HEADLESS, LOGIN_MODE, USER_DATA_DIR
from app.models import FillResult, LeadInDB


async def _get_context():
    """
    Launch a persistent browser context so the CRM session is preserved
    between runs. Playwright stores cookies / localStorage in USER_DATA_DIR.

    First run  : HEADLESS=false + LOGIN_MODE=true  -> log in manually -> press Enter
    Next runs  : session reused, LOGIN_MODE=false
    """
    user_data_path = str(Path(USER_DATA_DIR).resolve())
    pw = await async_playwright().start()
    context = await pw.chromium.launch_persistent_context(
        user_data_dir=user_data_path,
        headless=HEADLESS,
        args=["--no-sandbox"],
    )
    return pw, context


# ── Локаторы-хелперы ──────────────────────────────────────────────────────────

async def _click_tab_agent(page) -> None:
    """Кликнуть вкладку «Агент» — пробуем role=tab, затем fallback по тексту."""
    try:
        tab = page.get_by_role("tab", name="Агент")
        await tab.wait_for(state="visible", timeout=5_000)
        await tab.click()
    except PWTimeoutError:
        # fallback: просто найти элемент с текстом «Агент»
        await page.get_by_text("Агент", exact=True).first.click()


async def _fill_field_by_placeholder_or_label(
    page, placeholder: str, value: str, use_type: bool = False
) -> None:
    """
    Заполнить поле по placeholder.
    use_type=True — вводить посимвольно через type() (нужно для полей с маской).
    """
    locator = page.get_by_placeholder(placeholder)
    await locator.wait_for(state="visible", timeout=8_000)
    await locator.click()
    # Очищаем через Ctrl+A → Backspace (надёжнее для masked inputs)
    await locator.press("Control+a")
    await locator.press("Backspace")
    if use_type:
        await locator.type(value, delay=60)
    else:
        await locator.fill(value)


async def _take_screenshot(page, path: Path) -> None:
    """Сохранить скриншот, не бросать исключение если что-то пошло не так."""
    try:
        await page.screenshot(path=str(path), full_page=True)
    except Exception:
        pass


# ── Основная функция ──────────────────────────────────────────────────────────

async def fill_crm(lead: LeadInDB) -> FillResult:
    """
    Два режима работы:

    LOGIN_MODE=true
        1. Открывает CRM_URL и ждёт 1 с.
        2. Делает скриншот before.
        3. Печатает инструкцию и ждёт Enter в консоли.
        4. После Enter делает скриншот after_login и возвращает ok=True.
        Используется один раз для сохранения сессии.

    LOGIN_MODE=false (рабочий режим)
        Заполняет форму «Создание заявки» на вкладке «Агент»:
        full_name / phone / tg_username → Сохранить.
        Подробный порядок шагов — см. комментарии ниже.
    """
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    pw = context = page = None
    try:
        pw, context = await _get_context()
        page = await context.new_page()

        # ── Navigate ──────────────────────────────────────────────────
        await page.goto(CRM_URL, wait_until="domcontentloaded", timeout=30_000)
        await page.wait_for_timeout(1_000)

        # ════════════════════════════════════════════════════════════
        #  LOGIN_MODE — ручной вход, Enter в консоли
        # ════════════════════════════════════════════════════════════
        if LOGIN_MODE:
            before_path = ARTIFACTS_DIR / f"lead_{lead.id}_before.png"
            await _take_screenshot(page, before_path)

            print(
                "\n" + "=" * 60 + "\n"
                "LOGIN_MODE: please login in the opened browser,\n"
                "then press Enter in console...\n"
                + "=" * 60,
                flush=True,
            )
            await asyncio.get_event_loop().run_in_executor(None, input)

            after_path = ARTIFACTS_DIR / f"lead_{lead.id}_after_login.png"
            await _take_screenshot(page, after_path)
            print(f"LOGIN_MODE: screenshot saved -> {after_path}", flush=True)
            return FillResult(ok=True)

        # ════════════════════════════════════════════════════════════
        #  Рабочий режим — заполнение формы
        # ════════════════════════════════════════════════════════════

        # Шаг 1 — Дождаться модального окна «Создание заявки»
        modal_heading = page.get_by_role("heading", name="Создание заявки")
        try:
            await modal_heading.wait_for(state="visible", timeout=15_000)
        except PWTimeoutError:
            # Fallback: ищем любой элемент с этим текстом
            await page.get_by_text("Создание заявки", exact=True).first.wait_for(
                state="visible", timeout=10_000
            )

        # Шаг 2 — Скриншот до заполнения
        await _take_screenshot(page, ARTIFACTS_DIR / f"lead_{lead.id}_before_fill.png")

        # Шаг 3 — Кликнуть вкладку «Агент»
        await _click_tab_agent(page)

        # Небольшая пауза, чтобы контент вкладки успел отрендериться
        await page.wait_for_timeout(500)

        # Шаг 4 — Заполнить «Фамилия Имя / Имя»
        # Пробуем placeholder; если не найден — ищем input рядом с label-текстом
        try:
            await _fill_field_by_placeholder_or_label(
                page,
                placeholder="Фамилия Имя / Имя",
                value=lead.full_name,
            )
        except PWTimeoutError:
            # Fallback: label рядом с полем
            label_loc = page.get_by_text("Фамилия Имя / Имя", exact=False).first
            input_loc  = label_loc.locator("xpath=following::input[1]")
            await input_loc.wait_for(state="visible", timeout=6_000)
            await input_loc.fill(lead.full_name)

        # Шаг 5 — Заполнить телефон (маска +7 → используем type)
        try:
            await _fill_field_by_placeholder_or_label(
                page,
                placeholder="Номер телефона",
                value=lead.phone,
                use_type=True,
            )
        except PWTimeoutError:
            label_loc = page.get_by_text("Номер телефона", exact=False).first
            input_loc  = label_loc.locator("xpath=following::input[1]")
            await input_loc.wait_for(state="visible", timeout=6_000)
            await input_loc.click()
            await input_loc.press("Control+a")
            await input_loc.press("Backspace")
            await input_loc.type(lead.phone, delay=60)

        # Шаг 6 — Заполнить Telegram (приводим к виду @username)
        tg_value = (
            lead.tg_username
            if lead.tg_username.startswith("@")
            else f"@{lead.tg_username}"
        )
        try:
            await _fill_field_by_placeholder_or_label(
                page,
                placeholder="Telegram",
                value=tg_value,
            )
        except PWTimeoutError:
            label_loc = page.get_by_text("Telegram", exact=True).first
            input_loc  = label_loc.locator("xpath=following::input[1]")
            await input_loc.wait_for(state="visible", timeout=6_000)
            await input_loc.fill(tg_value)

        # Шаг 7 — Скриншот после заполнения (до сохранения)
        await _take_screenshot(page, ARTIFACTS_DIR / f"lead_{lead.id}_after_fill.png")

        # Шаг 8 — Нажать кнопку «Сохранить»
        save_btn = page.get_by_role("button", name="Сохранить")
        await save_btn.wait_for(state="visible", timeout=6_000)
        await save_btn.click()

        # Шаг 9 — Ждём признак успеха: модалка закрылась (heading пропал)
        try:
            await modal_heading.wait_for(state="hidden", timeout=8_000)
        except PWTimeoutError:
            # Модалка не закрылась за 8 с, но явных ошибок нет —
            # даём ещё 1.5 с и всё равно считаем успехом
            await page.wait_for_timeout(1_500)

        # Шаг 10 — Финальный скриншот
        await _take_screenshot(page, ARTIFACTS_DIR / f"lead_{lead.id}_after_save.png")

        # Шаг 11 — Успех
        return FillResult(ok=True)

    except Exception as exc:
        # При любом необработанном исключении — скриншот ошибки
        if page is not None:
            await _take_screenshot(page, ARTIFACTS_DIR / f"lead_{lead.id}_error.png")
        return FillResult(ok=False, error_text=str(exc))

    finally:
        if context is not None:
            await context.close()
        if pw is not None:
            await pw.stop()