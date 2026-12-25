import asyncio
import os
from html import escape

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove,
)
from dotenv import load_dotenv

load_dotenv()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
dp = Dispatcher()


class Navbat(StatesGroup):
    ism = State()
    xizmat = State()
    vaqt = State()
    telefon = State()
    tasdiq = State()


menyu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🍽 Narxlar"), KeyboardButton(text="📍 Manzil")],
        [KeyboardButton(text="📅 Navbatga yozilish")],
    ],
    resize_keyboard=True,
)

telefon_tugma = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)]],
    resize_keyboard=True,
)


def inline(prefix, variantlar):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=v, callback_data=f"{prefix}:{v}")]
        for v in variantlar
    ])


xizmatlar = inline("xizmat", ["Oddiy stol", "Oilaviy kabina", "Terrasa"])
vaqtlar = inline("vaqt", ["Ertaga 13:00", "Ertaga 19:00", "Indinga 13:00", "Indinga 19:00"])
tasdiqlash = InlineKeyboardMarkup(inline_keyboard=[[
    InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="tasdiq"),
    InlineKeyboardButton(text="✏️ Qaytadan", callback_data="qayta"),
]])


def xulosa(data):
    return (
        f"👤 Ism: {escape(data['ism'])}\n"
        f"🪑 Stol: {data['xizmat']}\n"
        f"🕒 Vaqt: {data['vaqt']}\n"
        f"📱 Telefon: {escape(data['telefon'])}"
    )


async def ism_sorash(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Navbat.ism)
    await message.answer("Ismingiz?\nTo'xtatish uchun: /bekor",
                         reply_markup=ReplyKeyboardRemove())


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Assalomu alaykum! Anor restorani botiga xush kelibsiz.",
                         reply_markup=menyu)


@dp.message(Command("bekor"))
async def bekor(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Yozilish bekor qilindi.", reply_markup=menyu)


@dp.message(Command("id"))
async def id_korsat(message: Message):
    await message.answer(f"Sizning ID: {message.from_user.id}")


@dp.message(F.text == "🍽 Narxlar")
async def narxlar(message: Message):
    await message.answer("Osh: 40 000\nShashlik: 18 000\nSalat: 25 000")


@dp.message(F.text == "📍 Manzil")
async def manzil(message: Message):
    await message.answer("Toshkent shahri. Har kuni 10:00–23:00.")


@dp.message(F.text == "📅 Navbatga yozilish")
async def boshlash(message: Message, state: FSMContext):
    await ism_sorash(message, state)


@dp.message(Navbat.ism)
async def ism_keldi(message: Message, state: FSMContext):
    ism = (message.text or "").strip()
    harflar = ism
    for belgi in " -'’‘ʻʼ`":
        harflar = harflar.replace(belgi, "")
    if not harflar.isalpha() or not 2 <= len(ism) <= 30:
        await message.answer("Ismni faqat harflar bilan yozing, masalan: Aziz")
        return
    await state.update_data(ism=ism)
    await state.set_state(Navbat.xizmat)
    await message.answer("Stol turini tanlang:", reply_markup=xizmatlar)


@dp.callback_query(Navbat.xizmat, F.data.startswith("xizmat:"))
async def xizmat_tanlandi(callback: CallbackQuery, state: FSMContext):
    await state.update_data(xizmat=callback.data.split(":", 1)[1])
    await state.set_state(Navbat.vaqt)
    await callback.message.edit_text("Vaqtni tanlang:", reply_markup=vaqtlar)
    await callback.answer()


@dp.callback_query(Navbat.vaqt, F.data.startswith("vaqt:"))
async def vaqt_tanlandi(callback: CallbackQuery, state: FSMContext):
    vaqt = callback.data.split(":", 1)[1]
    await state.update_data(vaqt=vaqt)
    await state.set_state(Navbat.telefon)
    await callback.message.edit_text(f"Tanlangan vaqt: {vaqt}")
    await callback.message.answer("Raqamingizni tugma orqali yuboring:",
                                  reply_markup=telefon_tugma)
    await callback.answer()


@dp.message(Navbat.telefon, F.contact)
async def telefon_keldi(message: Message, state: FSMContext):
    await state.update_data(telefon=message.contact.phone_number)
    await state.set_state(Navbat.tasdiq)
    data = await state.get_data()
    await message.answer("Raqam qabul qilindi.", reply_markup=ReplyKeyboardRemove())
    await message.answer(xulosa(data) + "\n\nHammasi to'g'rimi?",
                         reply_markup=tasdiqlash, parse_mode="HTML")


@dp.message(Navbat.telefon)
async def telefon_xato(message: Message):
    await message.answer("Iltimos, «📱 Raqamni yuborish» tugmasini bosing.",
                         reply_markup=telefon_tugma)


@dp.callback_query(Navbat.tasdiq, F.data == "tasdiq")
async def tasdiqlandi(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    await state.clear()
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    havola = f'<a href="tg://user?id={callback.from_user.id}">Mijoz profili</a>'
    try:
        await bot.send_message(
            ADMIN_ID, f"🔔 Yangi yozilish\n\n{xulosa(data)}\n{havola}",
            parse_mode="HTML")
    except Exception as xato:
        print("Egasiga yuborilmadi:", xato)
        await callback.message.answer("Xatolik yuz berdi, qaytadan urinib ko'ring.",
                                      reply_markup=menyu)
        return
    await callback.message.answer(
        f"✅ Siz navbatga yozildingiz!\n\n{xulosa(data)}",
        reply_markup=menyu, parse_mode="HTML")


@dp.callback_query(Navbat.tasdiq, F.data == "qayta")
async def qaytadan(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await ism_sorash(callback.message, state)


@dp.callback_query()
async def eski_tugma(callback: CallbackQuery):
    await callback.answer("Bu tugma hozir ishlamaydi.")


@dp.message()
async def boshqa(message: Message, state: FSMContext):
    if await state.get_state():
        await message.answer("Yuqoridagi tugmalardan birini tanlang yoki /bekor yozing.")
    else:
        await message.answer("Menyudan tanlang.", reply_markup=menyu)


async def main():
    bot = Bot(token=os.getenv("BOT_TOKEN"))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())