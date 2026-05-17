import telebot
from telebot import types
import sqlite3

TOKEN = '8929407375:AAHZzAm0RWlKqjCPZGA5MrfRdzhun7GC0V4'
bot = telebot.TeleBot(TOKEN)
SECRET_PASSWORD = "123"

user_data = {}

conn = sqlite3.connect('my_univer.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('''
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT,
        job TEXT,
        topic TEXT,
        question_text TEXT
    )
''')
conn.commit()

@bot.message_handler(commands=['start'])
def start_message(message):
    bot.clear_step_handler_by_chat_id(message.chat.id)
    user_id = message.from_user.id
    user_data[user_id] = {} 
    
    markup = types.ReplyKeyboardRemove()
    msg = bot.send_message(message.chat.id, "Вас приветствует @MezhdunarodnyBOT! Пожалуйста, введите свое имя:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_name_step)

def process_name_step(message):
    if message.text == '/start':
        start_message(message)
        return

    user_id = message.from_user.id
    name = message.text
    user_data[user_id]['name'] = name
    
    if "бурнасов" in name.lower():
        msg = bot.send_message(message.chat.id, "Введите пароль:")
        bot.register_next_step_handler(msg, process_password_step)
    else:
        msg = bot.send_message(message.chat.id, f"{name}, напишите свою должность:")
        bot.register_next_step_handler(msg, process_job_step)

def process_password_step(message):
    if message.text == '/start':
        start_message(message)
        return

    if message.text == SECRET_PASSWORD:
        bot.send_message(message.chat.id, "Доступ разрешен. Вы вошли как администратор.")
        show_admin_panel(message.chat.id) 
    else:
        msg = bot.send_message(message.chat.id, "Неверный пароль! \n\nПожалуйста, введите свое имя:")
        bot.register_next_step_handler(msg, process_name_step)

def show_admin_panel(chat_id):
    cursor.execute("SELECT id, name, job, topic FROM questions")
    questions = cursor.fetchall()

    if not questions:
        markup = types.ReplyKeyboardRemove()
        bot.send_message(chat_id, "Свежих вопросов пока нет! Чтобы выйти из режима администратора, нажмите /start", reply_markup=markup)
        return

    text = "Список вопросов:\n\n"
    for q in questions:
        text += f"ID: {q[0]} | {q[1]} ({q[2]}) — {q[3]}\n"

    text += "\nВведите номер (ID) вопроса, на который хотите ответить:"
    
    markup = types.ReplyKeyboardRemove()
    msg = bot.send_message(chat_id, text, reply_markup=markup)
    bot.register_next_step_handler(msg, process_admin_select_question)

def process_admin_select_question(message):
    if message.text == '/start':
        start_message(message)
        return

    q_id = message.text
    if not q_id.isdigit():
        msg = bot.send_message(message.chat.id, "Ошибка! Введите цифру (ID вопроса).")
        bot.register_next_step_handler(msg, process_admin_select_question)
        return

    cursor.execute("SELECT user_id, name, question_text FROM questions WHERE id = ?", (int(q_id),))
    row = cursor.fetchone()

    if not row:
        msg = bot.send_message(message.chat.id, "Вопрос с таким ID не найден. Введите другой номер:")
        bot.register_next_step_handler(msg, process_admin_select_question)
        return

    user_id, name, question_text = row
    
    admin_id = message.from_user.id
    user_data[admin_id]['target_user_id'] = user_id
    user_data[admin_id]['q_id'] = int(q_id)

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    btn_back = types.KeyboardButton("⬅️ Вернуться к списку")
    markup.add(btn_back)

    text = f"Вопрос от {name}:\n\n«{question_text}»\n\nНапишите свой ответ (он отправится пользователю) или нажмите кнопку ниже, чтобы вернуться к списку:"
    msg = bot.send_message(message.chat.id, text, reply_markup=markup)
    bot.register_next_step_handler(msg, process_admin_answer)

def process_admin_answer(message):
    if message.text == '/start':
        start_message(message)
        return

    admin_id = message.from_user.id
    
    if message.text == "⬅️ Вернуться к списку":
        show_admin_panel(admin_id)
        return

    answer_text = message.text
    target_user_id = user_data[admin_id]['target_user_id']
    q_id = user_data[admin_id]['q_id']

    try:
        bot.send_message(target_user_id, f"🔔 Вам пришел ответ!\n\n{answer_text}")
        bot.send_message(admin_id, "✅ Ответ успешно доставлен!")
    except Exception:
        bot.send_message(admin_id, "❌ Ошибка: Не удалось отправить сообщение. Возможно, пользователь заблокировал бота.")

    cursor.execute("DELETE FROM questions WHERE id = ?", (q_id,))
    conn.commit()

    show_admin_panel(admin_id)

def process_job_step(message):
    if message.text == '/start':
        start_message(message)
        return

    user_id = message.from_user.id
    user_data[user_id]['job'] = message.text
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True, row_width=1)
    btn1 = types.KeyboardButton("Университет")
    btn2 = types.KeyboardButton("Личное")
    btn3 = types.KeyboardButton("Мировая политика")
    markup.add(btn1, btn2, btn3)

    msg = bot.send_message(message.chat.id, "Теперь выберите тему вашего вопроса из меню ниже:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_topic_step)

def process_topic_step(message):
    if message.text == '/start':
        start_message(message)
        return

    valid_topics = ["Университет", "Личное", "Мировая политика"]
    if message.text not in valid_topics:
        msg = bot.send_message(message.chat.id, "Пожалуйста, выберите тему, используя кнопки.")
        bot.register_next_step_handler(msg, process_topic_step)
        return

    user_id = message.from_user.id
    user_data[user_id]['topic'] = message.text
    
    markup = types.ReplyKeyboardRemove()
    msg = bot.send_message(message.chat.id, f"Тема '{message.text}' принята. Напишите ваш вопрос:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_question_step)

def process_question_step(message):
    if message.text == '/start':
        start_message(message)
        return

    user_id = message.from_user.id
    question_text = message.text
    
    name = user_data[user_id]['name']
    job = user_data[user_id]['job']
    topic = user_data[user_id]['topic']
    
    cursor.execute('''
        INSERT INTO questions (user_id, name, job, topic, question_text)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, name, job, topic, question_text))
    conn.commit()
    
    user_data.pop(user_id, None)

    bot.send_message(message.chat.id, "Ваш вопрос успешно отправлен. Чтобы задать еще один, нажмите /start")

print("Бот запущен...")
bot.polling(none_stop=True)