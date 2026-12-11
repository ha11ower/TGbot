import asyncio
import csv
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "9221528101:AAF9eVcLwmlOhKekqpz5a7u5BJDsfn73hAM")
ADMIN_ID = int(os.getenv("ADMIN_ID", "1402716634"))
FILE_NAME = os.getenv("FILE_NAME", "applications.csv")

# --- СОСТОЯНИЯ (FSM) ---
class ApplicationStates(StatesGroup):
    nickname = State()
    hours = State()
    rating = State()
    notes = State()

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# --- ХЕНДЛЕРЫ ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.set_state(ApplicationStates.nickname)
    await message.answer(
        "🔥 <b>Привет! Заявка на турнир по CS.</b>\n\n"
        "Давай заполним анкету. Для начала введи свой <b>никнейм в игре</b>: ",
        parse_mode="HTML"
    )

@dp.message(ApplicationStates.nickname)
async def process_nickname(message: types.Message, state: FSMContext):
    await state.update_data(nickname=message.text)
    await state.set_state(ApplicationStates.hours)
    await message.answer("✅ Принято. Теперь напиши, сколько часов ты наиграл в CS (только число):")

@dp.message(ApplicationStates.hours, F.text.isdigit())
async def process_hours(message: types.Message, state: FSMContext):
    await state.update_data(hours=message.text)
    await state.set_state(ApplicationStates.rating)
    await message.answer("✅ Отлично. И последнее: укажи свой рейтинг (Faceit lvl/ELO или Premier или как чувствуешь):")

@dp.message(ApplicationStates.hours)
async def process_hours_error(message: types.Message):
    await message.answer("⚠️ Пожалуйста, введи количество часов числом (например: 1500).")

@dp.message(ApplicationStates.rating)
async def process_rating(message: types.Message, state: FSMContext):
    await state.update_data(rating=message.text)
    await state.set_state(ApplicationStates.notes)
    await message.answer(
        "✅ Принято. И последний вопрос:\n\n"
        "📝 <b>Заметки / Команда</b>\n"
        "Напиши, с кем ты хочешь играть (никнеймы тиммейтов), или оставь любую доп. информацию.\n\n"
        "Если ничего не нужно — просто отправь <b>-</b> или <b>нет</b>: ",
        parse_mode="HTML"
    )

@dp.message(ApplicationStates.notes)
async def process_notes(message: types.Message, state: FSMContext):
    data = await state.get_data()
    notes_text = message.text.strip()
    if notes_text.lower() in ("-", "нет", "no", "none"):
        notes_text = "— (без заметок)"

    user_text = (
        f"🚨 <b>НОВАЯ ЗАЯВКА НА ТУРНИР</b> 🚨\n\n"
        f"👤 <b>Никнейм:</b> {data['nickname']}\n"
        f"⏱ <b>Часы:</b> {data['hours']}\n"
        f"🏆 <b>Рейтинг:</b> {data['rating']}\n"
        f"📝 <b>Заметки/Команда:</b> {notes_text}\n\n"
        f"🆔 <b>ID игрока:</b> <code>{message.from_user.id}</code>\n"
        f"🔗 <a href='tg://user?id={message.from_user.id}'>Написать игроку</a>"
    )

    try:
        await bot.send_message(ADMIN_ID, user_text, parse_mode="HTML", disable_web_page_preview=True)
    except Exception as e:
        print(f"Ошибка отправки админу: {e}")

    file_exists = os.path.isfile(FILE_NAME)
    with open(FILE_NAME, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(["Никнейм", "Часы", "Рейтинг", "Заметки", "Telegram ID", "Username"])
        writer.writerow([
            data['nickname'],
            data['hours'],
            data['rating'],
            notes_text,
            message.from_user.id,
            message.from_user.username
        ])

    await message.answer(
        "✅ <b>Заявка успешно отправлена!</b>\n"
        "Ожидай решения организаторов. Удачи на турнире! 🍀",
        parse_mode="HTML"
    )
    await state.clear()


# --- 🆕 КОМАНДА ДЛЯ АДМИНА: СКАЧАТЬ CSV ---
@dp.message(Command("getcsv"))
async def cmd_getcsv(message: types.Message):
    # Защита: только админ может скачивать файл
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ У тебя нет доступа к этой команде.")
        return

    if not os.path.isfile(FILE_NAME):
        await message.answer("⚠️ Файл с заявками пока пустой.")
        return

    try:
        await message.answer_document(
            types.FSInputFile(FILE_NAME),
            caption=f"📊 Файл с заявками. Путь: <code>{FILE_NAME}</code>",
            parse_mode="HTML"
        )
    except Exception as e:
        await message.answer(f"❌ Ошибка при отправке файла: {e}")


@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    """Показывает краткую статистику по заявкам"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ У тебя нет доступа к этой команде.")
        return

    if not os.path.isfile(FILE_NAME):
        await message.answer("⚠️ Файл с заявками пока пустой.")
        return

    with open(FILE_NAME, mode='r', encoding='utf-8') as file:
        reader = list(csv.reader(file))
        total = len(reader) - 1  # минус заголовок
        await message.answer(f"📊 <b>Статистика заявок:</b>\n\nВсего подано: <b>{total}</b>", parse_mode="HTML")


async def main():
    print("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
