import telebot
from telebot import types
import sqlite3
from datetime import datetime, timedelta
import schedule
import time
import threading
from dateutil import parser
import os

# Инициализация бота
bot = telebot.TeleBot('7775278445:AAGjKKgGjQUaoSi17ghOTeO4-I__Gqm46Zs')  # Замени на свой токен

# Создание базы данных
def init_db():
    conn = sqlite3.connect('birthdays.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS birthdays
                 (user_id INTEGER, name TEXT, date TEXT)''')
    conn.commit()
    conn.close()

# Добавление дня рождения
def add_birthday(user_id, name, date):
    conn = sqlite3.connect('birthdays.db')
    c = conn.cursor()
    c.execute("INSERT INTO birthdays VALUES (?, ?, ?)", (user_id, name, date))
    conn.commit()
    conn.close()

# Получение списка дней рождения
def get_birthdays(user_id):
    conn = sqlite3.connect('birthdays.db')
    c = conn.cursor()
    c.execute("SELECT name, date FROM birthdays WHERE user_id=?", (user_id,))
    birthdays = c.fetchall()
    conn.close()
    return birthdays

# Удаление дня рождения
def delete_birthday(user_id, name):
    conn = sqlite3.connect('birthdays.db')
    c = conn.cursor()
    c.execute("DELETE FROM birthdays WHERE user_id=? AND name=?", (user_id, name))
    conn.commit()
    conn.close()

# Клавиатура главного меню
def main_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(types.KeyboardButton("🎂 Добавить день рождения"))
    keyboard.add(types.KeyboardButton("📋 Мой список"))
    keyboard.add(types.KeyboardButton("❓ Помощь"))
    return keyboard

# Обработчик команды /start
@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(
        message.chat.id,
        "Привет! Я помогу тебе не забывать о днях рождениях твоих друзей и близких! 🎉\n\n"
        "Используй кнопки ниже для управления:",
        reply_markup=main_keyboard()
    )

# Обработчик текстовых сообщений
@bot.message_handler(func=lambda message: True)
def handle_text(message):
    if message.text == "🎂 Добавить день рождения":
        msg = bot.send_message(
            message.chat.id,
            "Отправь имя и дату в формате:\n"
            "Имя: ДД.ММ\n\n"
            "Например: Анна: 15.03"
        )
        bot.register_next_step_handler(msg, add_birthday_step)
    
    elif message.text == "📋 Мой список":
        show_birthdays(message)
    
    elif message.text == "❓ Помощь":
        bot.send_message(
            message.chat.id,
            "Как пользоваться ботом:\n\n"
            "• Добавить день рождения - сохранить новую дату\n"
            "• Мой список - посмотреть все сохраненные даты\n"
            "• Бот будет напоминать о дне рождения за день до и в сам день рождения\n"
            "• Для удаления используй /delete ИМЯ",
            reply_markup=main_keyboard()
        )

# Шаг добавления дня рождения
def add_birthday_step(message):
    try:
        text = message.text
        if ':' in text:
            name, date_str = text.split(':', 1)
            name = name.strip()
            date_str = date_str.strip()
            
            # Проверка формата даты
            parsed_date = parser.parse(date_str, dayfirst=True)
            formatted_date = parsed_date.strftime("%d.%m")
            
            add_birthday(message.chat.id, name, formatted_date)
            bot.send_message(
                message.chat.id,
                f"✅ День рождения {name} ({formatted_date}) добавлен!",
                reply_markup=main_keyboard()
            )
        else:
            bot.send_message(
                message.chat.id,
                "❌ Неправильный формат. Используй: Имя: ДД.ММ",
                reply_markup=main_keyboard()
            )
    except Exception as e:
        bot.send_message(
            message.chat.id,
            "❌ Ошибка! Проверь формат даты (ДД.ММ)",
            reply_markup=main_keyboard()
        )

# Показать список дней рождения
def show_birthdays(message):
    birthdays = get_birthdays(message.chat.id)
    
    if not birthdays:
        bot.send_message(
            message.chat.id,
            "📭 Список пуст. Добавь первый день рождения!",
            reply_markup=main_keyboard()
        )
        return
    
    # Сортируем по дате
    birthdays.sort(key=lambda x: datetime.strptime(x[1], "%d.%m"))
    
    response = "📋 Твой список дней рождения:\n\n"
    for name, date in birthdays:
        response += f"• {name}: {date}\n"
    
    response += "\nДля удаления используй /delete ИМЯ"
    
    bot.send_message(message.chat.id, response, reply_markup=main_keyboard())

# Команда удаления
@bot.message_handler(commands=['delete'])
def delete_command(message):
    try:
        name = message.text.replace('/delete', '').strip()
        if name:
            delete_birthday(message.chat.id, name)
            bot.send_message(
                message.chat.id,
                f"✅ {name} удален из списка!",
                reply_markup=main_keyboard()
            )
        else:
            bot.send_message(
                message.chat.id,
                "❌ Укажи имя: /delete ИМЯ",
                reply_markup=main_keyboard()
            )
    except:
        bot.send_message(
            message.chat.id,
            "❌ Ошибка при удалении",
            reply_markup=main_keyboard()
        )

# Функция проверки дней рождения
def check_birthdays():
    while True:
        try:
            conn = sqlite3.connect('birthdays.db')
            c = conn.cursor()
            c.execute("SELECT * FROM birthdays")
            all_birthdays = c.fetchall()
            conn.close()
            
            today = datetime.now().strftime("%d.%m")
            tomorrow = (datetime.now() + timedelta(days=1)).strftime("%d.%m")
            
            for user_id, name, date in all_birthdays:
                if date == today:
                    bot.send_message(
                        user_id,
                        f"🎉 СЕГОДНЯ ДЕНЬ РОЖДЕНИЯ У {name}! 🎉\n"
                        "Не забудь поздравить! 🎂"
                    )
                elif date == tomorrow:
                    bot.send_message(
                        user_id,
                        f"⏰ Завтра день рождения у {name}! "
                        "Подготовь поздравление! 🎁"
                    )
        except Exception as e:
            print(f"Ошибка проверки: {e}")
        
        time.sleep(43200)  # Проверка каждый час

# Запуск бота
if __name__ == '__main__':
    init_db()
    
    # Запуск проверки дней рождения в отдельном потоке
    reminder_thread = threading.Thread(target=check_birthdays, daemon=True)
    reminder_thread.start()
    
    print("Бот запущен...")
    bot.polling(none_stop=True)