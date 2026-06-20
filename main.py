import os
import json
import uuid

import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
BOT_USERNAME = os.getenv("BOT_USERNAME")

bot = telebot.TeleBot(TOKEN)

DATA_FILE = "mirrors.json"

reply_state = {}


def load_data():
    if not os.path.exists(DATA_FILE):
        return {}

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


mirrors = load_data()


@bot.message_handler(commands=["start"])
def start(message):
    args = message.text.split(maxsplit=1)

    # пользователь открыл чужую ссылку
    if len(args) > 1:
        code = args[1]

        if code in mirrors:
            mirrors[f"user_{message.chat.id}"] = code
            save_data(mirrors)

            bot.send_message(
                message.chat.id,
                "Теперь можете отправить сообщение."
            )
        else:
            bot.send_message(
                message.chat.id,
                "Ссылка недействительна."
            )

        return

    # владелец открывает бота
    owner_key = f"owner_{message.chat.id}"

    if owner_key not in mirrors:
        code = uuid.uuid4().hex[:8]
        mirrors[owner_key] = code
        mirrors[code] = message.chat.id
        save_data(mirrors)
    else:
        code = mirrors[owner_key]

    link = f"https://t.me/{BOT_USERNAME}?start={code}"

    bot.send_message(
        message.chat.id,
        "Бот создан проектом https://t.me/endz5\n\n"
        f"Ваш код: {code}\n\n"
        f"Ваша ссылка:\n{link}"
    )


@bot.message_handler(
    func=lambda m: m.chat.id in reply_state,
    content_types=["text"]
)
def admin_reply(message):
    target = reply_state.pop(message.chat.id)

    bot.send_message(target, message.text)
    bot.send_message(message.chat.id, "Ответ отправлен.")


@bot.message_handler(content_types=["text"])
def incoming(message):
    key = f"user_{message.chat.id}"

    if key not in mirrors:
        return

    code = mirrors[key]
    admin_id = mirrors.get(code)

    if not admin_id:
        return

    username = (
        f"@{message.from_user.username}"
        if message.from_user.username
        else "Не указан"
    )

    full_name = (
        f"{message.from_user.first_name or ''} "
        f"{message.from_user.last_name or ''}"
    ).strip()

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(
            "Ответить",
            callback_data=f"reply:{message.chat.id}"
        )
    )

    text = (
        "Новое сообщение\n\n"
        f"Юзернейм: {username}\n"
        f"Имя: {full_name}\n\n"
        f"Сообщение:\n{message.text}"
    )

    bot.send_message(
        admin_id,
        text,
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("reply:"))
def reply(call):
    user_id = int(call.data.split(":")[1])

    reply_state[call.message.chat.id] = user_id

    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "Введите ответ.")


print("[SYSTEM] Бот запущен")

while True:
    try:
        print("[SYSTEM] Бот запущен")

        bot.infinity_polling(
            timeout=60,
            long_polling_timeout=60,
            skip_pending=True
        )

    except Exception as e:
        print(f"[ERROR] {e}")
        import time
        time.sleep(5)