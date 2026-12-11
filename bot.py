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
USERS_FILE = os.getenv("USERS_FILE", "users.txt")

# --- СОСТОЯНИЯ (FSM) ---
class ApplicationStates(StatesGroup):
    nickname = State()
    hours = State()
    rating = State()
    notes = State()

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# --- ФУНКЦИИ ДЛЯ РАБОТЫ С ПОЛЬЗОВАТЕЛЯМИ ---
def add_user(user_id: int):
    """Добавляет пользователя в список, если его там еще нет"""
    if not os.path.isfile(USERS_FILE):
        with open(USERS_FILE, mode='w', encoding='utf-8') as file:
            file.write(f"{user_id}\n")
        return
    
    with open(USERS_FILE, mode='r', encoding='utf-8') as file:
        existing_users = [line.strip() for line in file.readlines()]
    
    if str(user_id) not in existing_users:
        with open(USERS_FILE, mode='a', encoding='utf-8') as file:
            file.write(f"{user_id}\n")

def get_all_users() -> list:
    """Получает список всех пользователей"""
    if not os.path.isfile(USERS_FILE):
        return []
    
    with open(USERS_FILE, mode='r', encoding='utf-8') as file:
        users = [int(line.strip()) for line in file.readlines() if line.strip()]
    return users

# --- ХЕНДЛЕРЫ ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    # Сохраняем пользователя
    add_user(message.from_user.id)
    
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


# --- 🆕 МАССОВАЯ РАССЫЛКА ---
@dp.message(Command("broadcast"))
async def cmd_broadcast(message: types.Message):
    """Отправляет сообщение всем пользователям"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ У тебя нет доступа к этой команде.")
        return

    # Получаем текст для рассылки (всё, что после команды /broadcast)
    text_to_send = message.text.replace("/broadcast", "", 1).strip()
    
    if not text_to_send:
        await message.answer(
            "⚠️ <b>Как использовать:</b>\n\n"
            "<code>/broadcast Текст сообщения</code>\n\n"
            "Пример:\n"
            "<code>/broadcast Привет! Турнир состоится 15 декабря в 18:00</code>",
            parse_mode="HTML"
        )
        return

    users = get_all_users()
    if not users:
        await message.answer("⚠️ Список пользователей пуст.")
        return

    await message.answer(f"📤 Начинаю рассылку для <b>{len(users)}</b> пользователей...")

    success_count = 0
    fail_count = 0

    for user_id in users:
        try:
            await bot.send_message(user_id, text_to_send)
            success_count += 1
            await asyncio.sleep(0.05)  # Задержка, чтобы не получить бан от Telegram
        except Exception as e:
            fail_count += 1
            print(f"Не удалось отправить сообщение пользователю {user_id}: {e}")

    await message.answer(
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"📤 Отправлено успешно: <b>{success_count}</b>\n"
        f"❌ Не доставлено: <b>{fail_count}</b>\n"
        f"📊 Всего пользователей: <b>{len(users)}</b>",
        parse_mode="HTML"
    )


@dp.message(Command("users"))
async def cmd_users(message: types.Message):
    """Показывает количество зарегистрированных пользователей"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ У тебя нет доступа к этой команде.")
        return

    users = get_all_users()
    await message.answer(
        f"👥 <b>Статистика пользователей:</b>\n\n"
        f"Всего зарегистрировано: <b>{len(users)}</b>",
        parse_mode="HTML"
    )


async def main():
    print("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
if __name__ == "__main__":
    asyncio.run(main())
