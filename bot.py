import asyncio
import csv
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# --- НАСТРОЙКИ ---
BOT_TOKEN = "9221528101:AAF9eVcLwmlOhKekqpz5a7u5BJDsfn73hAM"  # Вставьте токен от BotFather
ADMIN_ID = 1402716634        # Вставьте свой числовой ID
FILE_NAME = "applications.csv"# Файл, куда будут сохраняться заявки

# --- СОСТОЯНИЯ (FSM) ---
class ApplicationStates(StatesGroup):
    nickname = State()
    hours = State()
    rating = State()
    notes = State()  # <-- НОВОЕ СОСТОЯНИЕ

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# --- ХЕНДЛЕРЫ (ОБРАБОТЧИКИ) ---

# 1. Команда /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.set_state(ApplicationStates.nickname)
    await message.answer(
        "🔥 <b>Привет! Заявка на турнир по CS.</b>\n\n"
        "Давай заполним анкету. Для начала введи свой <b>никнейм в игре</b>:",
        parse_mode="HTML"
    )

# 2. Получаем никнейм
@dp.message(ApplicationStates.nickname)
async def process_nickname(message: types.Message, state: FSMContext):
    await state.update_data(nickname=message.text)
    await state.set_state(ApplicationStates.hours)
    await message.answer("✅ Принято. Теперь напиши, сколько часов ты наиграл в CS (только число):")

# 3. Получаем часы (с проверкой на число)
@dp.message(ApplicationStates.hours, F.text.isdigit())
async def process_hours(message: types.Message, state: FSMContext):
    await state.update_data(hours=message.text)
    await state.set_state(ApplicationStates.rating)
    await message.answer("✅ Отлично. И последнее: укажи свой рейтинг(Faceit lvl/ELO или Premier или как чувствуешь):")

# Обработка ошибки, если ввели не число в шаге с часами
@dp.message(ApplicationStates.hours)
async def process_hours_error(message: types.Message):
    await message.answer("⚠️ Пожалуйста, введи количество часов числом (например: 1500).")

# 4. Получаем рейтинг и переходим к заметкам
@dp.message(ApplicationStates.rating)
async def process_rating(message: types.Message, state: FSMContext):
    await state.update_data(rating=message.text)
    await state.set_state(ApplicationStates.notes)
    await message.answer(
        "✅ Принято. И последний вопрос:\n\n"
        "📝 <b>Заметки / Команда</b>\n"
        "Напиши, с кем ты хочешь играть (никнеймы тиммейтов), или оставь любую доп. информацию.\n\n"
        "Если ничего не нужно — просто отправь <b>-</b> или <b>нет</b>:",
        parse_mode="HTML"
    )

# 5. Получаем заметки и отправляем заявку
@dp.message(ApplicationStates.notes)
async def process_notes(message: types.Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    
    # Если игрок отправил "-" или "нет" — считаем, что заметок нет
    notes_text = message.text.strip()
    if notes_text.lower() in ("-", "нет", "no", "none"):
        notes_text = "— (без заметок)"
    
    # Формируем текст для вас (админа)
    user_text = (
        f"🚨 <b>НОВАЯ ЗАЯВКА НА ТУРНИР</b> 🚨\n\n"
        f"👤 <b>Никнейм:</b> {data['nickname']}\n"
        f"⏱ <b>Часы:</b> {data['hours']}\n"
        f"🏆 <b>Рейтинг:</b> {data['rating']}\n"
        f"📝 <b>Заметки/Команда:</b> {notes_text}\n\n"
        f"🆔 <b>ID игрока:</b> <code>{message.from_user.id}</code>\n"
        f"🔗 <a href='tg://user?id={message.from_user.id}'>Написать игроку</a>"
    )
    
    # 1. Отправляем вам в личку
    try:
        await bot.send_message(ADMIN_ID, user_text, parse_mode="HTML", disable_web_page_preview=True)
    except Exception as e:
        print(f"Ошибка отправки админу: {e}")

    # 2. Сохраняем в CSV файл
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

    # 3. Отвечаем игроку
    await message.answer(
        "✅ <b>Заявка успешно отправлена!</b>\n"
        "Ожидай решения организаторов. Удачи на турнире! 🍀",
        parse_mode="HTML"
    )
    
    # Сбрасываем состояние
    await state.clear()

# --- ЗАПУСК ---
async def main():
    print("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())