"""
Бот «Сделаю — приём заявок» (демо для портфолио).
aiogram 3.x. Меню → Услуги / Цены / Оставить заявку / Контакты.
Заявка собирается диалогом (имя → контакт → задача) и уходит владельцу.
"""
import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
)

try:
    from config import BOT_TOKEN, ADMIN_ID, PROXY
except ImportError:  # запуск через переменные окружения
    BOT_TOKEN = os.getenv("BOT_TOKEN", "")
    ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
    PROXY = os.getenv("HTTPS_PROXY") or os.getenv("HTTP_PROXY")

# ENV может переопределить (удобно для запуска в облаке без config.py)
ADMIN_ID = int(os.getenv("ADMIN_ID", ADMIN_ID) or 0)
BOT_TOKEN = os.getenv("BOT_TOKEN", BOT_TOKEN)
PROXY = os.getenv("PROXY", PROXY or "") or None  # в облаке прокси не нужен

logging.basicConfig(level=logging.INFO)
# Telegram в РФ часто доступен только через прокси/VPN — пускаем трафик через него.
session = AiohttpSession(proxy=PROXY) if PROXY else None
bot = Bot(BOT_TOKEN, session=session)
dp = Dispatcher()


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧰 Услуги", callback_data="services"),
         InlineKeyboardButton(text="💰 Цены", callback_data="prices")],
        [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="order")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")],
    ])


SERVICES = (
    "<b>Что делаю под ключ:</b>\n\n"
    "🖥 <b>Лендинги и мини-сайты</b> — адаптив + форма заявки\n"
    "🤖 <b>Telegram-боты</b> — приём заявок, каталог, запись\n"
    "📊 <b>Презентации</b> — 10–20 слайдов PowerPoint/PDF\n"
    "📈 <b>Excel и данные</b> — формулы, сводные, парсинг"
)
PRICES = (
    "<b>Цены (от):</b>\n\n"
    "• Лендинг — от 4 000 ₽\n"
    "• Telegram-бот — от 2 500 ₽\n"
    "• Презентация — от 800 ₽\n"
    "• Excel / парсинг — от 700 ₽\n\n"
    "Точную цену назову после ТЗ — 1–2 правки уже включены."
)
CONTACTS = (
    "<b>Контакты:</b>\n\n"
    "✈️ Telegram: @NikolayLez\n"
    "✉️ Почта: niclezin@gmail.com\n"
    "🌐 Портфолио: https://sdelayu.netlify.app/"
)


class Order(StatesGroup):
    name = State()
    contact = State()
    task = State()


@dp.message(CommandStart())
async def start(m: Message):
    await m.answer(
        f"Здравствуйте, {m.from_user.first_name}! 👋\n\n"
        "Это бот «Сделаю» — соберу сайт, бота, презентацию или обработаю "
        "данные под ключ. Выберите, что интересно:",
        reply_markup=main_menu(),
    )


@dp.message(Command("id"))
async def whoami(m: Message):
    await m.answer(f"Ваш Telegram ID: <code>{m.from_user.id}</code>", parse_mode="HTML")


@dp.callback_query(F.data == "services")
async def cb_services(c: CallbackQuery):
    await c.message.answer(SERVICES, parse_mode="HTML", reply_markup=main_menu())
    await c.answer()


@dp.callback_query(F.data == "prices")
async def cb_prices(c: CallbackQuery):
    await c.message.answer(PRICES, parse_mode="HTML", reply_markup=main_menu())
    await c.answer()


@dp.callback_query(F.data == "contacts")
async def cb_contacts(c: CallbackQuery):
    await c.message.answer(CONTACTS, parse_mode="HTML", reply_markup=main_menu())
    await c.answer()


@dp.callback_query(F.data == "order")
async def cb_order(c: CallbackQuery, state: FSMContext):
    await state.set_state(Order.name)
    await c.message.answer("Оставим заявку 📝\n\nКак вас зовут?")
    await c.answer()


@dp.message(Order.name)
async def order_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text)
    await state.set_state(Order.contact)
    await m.answer("Как с вами связаться? (Telegram, телефон или e-mail)")


@dp.message(Order.contact)
async def order_contact(m: Message, state: FSMContext):
    await state.update_data(contact=m.text)
    await state.set_state(Order.task)
    await m.answer("Опишите задачу в паре предложений 👇")


@dp.message(Order.task)
async def order_task(m: Message, state: FSMContext):
    await state.update_data(task=m.text)
    data = await state.get_data()
    await state.clear()

    summary = (
        "🆕 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data['name']}\n"
        f"📞 Связь: {data['contact']}\n"
        f"📋 Задача: {data['task']}\n"
        f"— от @{m.from_user.username or m.from_user.id}"
    )
    if ADMIN_ID:
        try:
            await bot.send_message(ADMIN_ID, summary, parse_mode="HTML")
        except Exception as e:  # noqa
            logging.warning("Не удалось отправить заявку владельцу: %s", e)

    await m.answer(
        "Спасибо! ✅ Заявка принята — свяжусь с вами в ближайшее время.",
        reply_markup=main_menu(),
    )


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Бот запущен. ADMIN_ID=%s", ADMIN_ID)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
