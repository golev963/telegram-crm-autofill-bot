import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from pydantic import ValidationError

from app.config import TELEGRAM_BOT_TOKEN
from app.db import create_lead, init_db, update_lead_status
from app.crm_fill import fill_crm
from app.models import LeadCreate

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# -- FSM States
class LeadForm(StatesGroup):
    full_name   = State()
    phone       = State()
    tg_username = State()


# -- Keyboards
def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="\u274c Отмена")]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def start_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="\U0001f4cb Создать заявку")]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


# -- Helpers
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Операция отменена.", reply_markup=start_kb())


# -- Handlers
async def handle_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "\U0001f44b Привет! Я помогу создать заявку в CRM.\n"
        "Нажмите кнопку ниже, чтобы начать.",
        reply_markup=start_kb(),
    )


async def handle_new_lead(message: Message, state: FSMContext) -> None:
    await state.set_state(LeadForm.full_name)
    await message.answer(
        "Шаг 1/3 — Введите полное имя клиента:",
        reply_markup=cancel_kb(),
    )


async def handle_full_name(message: Message, state: FSMContext) -> None:
    if message.text == "\u274c Отмена":
        return await cmd_cancel(message, state)
    try:
        LeadCreate.model_validate(
            {"full_name": message.text, "phone": "+70000000000", "tg_username": "stub"}
        )
    except ValidationError as e:
        errors = "; ".join(err["msg"] for err in e.errors())
        await message.answer(f"\u26a0\ufe0f {errors}\nПопробуйте ещё раз:")
        return
    await state.update_data(full_name=message.text.strip())
    await state.set_state(LeadForm.phone)
    await message.answer("Шаг 2/3 — Введите телефон клиента (например: +79001234567):")


async def handle_phone(message: Message, state: FSMContext) -> None:
    if message.text == "\u274c Отмена":
        return await cmd_cancel(message, state)
    try:
        LeadCreate.model_validate(
            {"full_name": "Stub Name", "phone": message.text, "tg_username": "stub"}
        )
    except ValidationError as e:
        errors = "; ".join(err["msg"] for err in e.errors())
        await message.answer(f"\u26a0\ufe0f {errors}\nПопробуйте ещё раз:")
        return
    await state.update_data(phone=message.text.strip())
    await state.set_state(LeadForm.tg_username)
    await message.answer("Шаг 3/3 — Введите Telegram-username клиента (без @):")


async def handle_tg_username(message: Message, state: FSMContext) -> None:
    if message.text == "\u274c Отмена":
        return await cmd_cancel(message, state)

    data = await state.get_data()
    raw = {
        "full_name":   data["full_name"],
        "phone":       data["phone"],
        "tg_username": message.text,
    }
    try:
        lead_data = LeadCreate.model_validate(raw)
    except ValidationError as e:
        errors = "; ".join(err["msg"] for err in e.errors())
        await message.answer(f"\u26a0\ufe0f {errors}\nПопробуйте ещё раз:")
        return

    await state.clear()

    # Save to DB
    lead = create_lead(lead_data)
    await message.answer(
        f"\u2705 Заявка #{lead.id} сохранена!\n"
        f"\U0001f464 {lead.full_name}\n"
        f"\U0001f4de {lead.phone}\n"
        f"\U0001f517 @{lead.tg_username}\n\n"
        "\u23f3 Запускаю заполнение CRM...",
        reply_markup=ReplyKeyboardRemove(),
    )

    # Fill CRM
    try:
        result = await fill_crm(lead)
        result_ok  = result.ok
        error_msg  = result.error_text
    except Exception as exc:
        logger.exception("Unexpected error in fill_crm for lead %d", lead.id)
        result_ok = False
        error_msg = str(exc)

    # Update DB status
    if result_ok:
        update_lead_status(lead.id, "success")
        await message.answer(
            f"\U0001f389 Заявка #{lead.id} успешно заполнена в CRM!",
            reply_markup=start_kb(),
        )
    else:
        update_lead_status(lead.id, "failed", error_msg)
        await message.answer(
            f"\u26a0\ufe0f Заявка #{lead.id} сохранена в БД, но CRM не заполнена.\n"
            f"Причина: <code>{error_msg}</code>\n\n"
            "Скриншот сохранён в папку <code>artifacts/</code>.",
            parse_mode="HTML",
            reply_markup=start_kb(),
        )


# -- Main
async def main() -> None:
    init_db()
    logger.info("Database initialised.")

    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    dp  = Dispatcher(storage=MemoryStorage())

    dp.message.register(handle_start,       Command("start"))
    dp.message.register(handle_new_lead,    F.text == "\U0001f4cb Создать заявку")
    dp.message.register(handle_full_name,   LeadForm.full_name)
    dp.message.register(handle_phone,       LeadForm.phone)
    dp.message.register(handle_tg_username, LeadForm.tg_username)

    logger.info("Bot is starting...")
    await dp.start_polling(bot, allowed_updates=["message"])


if __name__ == "__main__":
    asyncio.run(main())
