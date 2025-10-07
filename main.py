import telebot
from telebot import types
import json
import time
from config import TOKEN, ADMIN_ID, ADMIN_USERNAME

bot = telebot.TeleBot(TOKEN)
user_state = {}
upload_state = {}  # admin video yuklayotgan qismlar

# --- Yordamchi funksiyalar ---
def load_data():
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_data(data):
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# --- START ---
@bot.message_handler(commands=['start'])
def start(message):
    user_state[message.chat.id] = "main"

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("🎥 Salohiddin Ayyubiy barcha qismlar (uzbek tilida)")
    btn2 = types.KeyboardButton("📞 Admin bilan bog‘lanish")

    if message.chat.id == ADMIN_ID:
        btn3 = types.KeyboardButton("🛠 Xabarlar muharriri")
        btn4 = types.KeyboardButton("📊 Statistika")
        markup.add(btn1, btn2)
        markup.add(btn3, btn4)
    else:
        markup.add(btn1, btn2)

    bot.send_message(
        message.chat.id,
        "🎬 Salohiddin Ayyubiy botiga xush kelibsiz!\nQuyidagi tugmalardan birini tanlang:",
        reply_markup=markup
    )

# --- Barcha qismlar menyusi ---
@bot.message_handler(func=lambda m: m.text == "🎥 Salohiddin Ayyubiy barcha qismlar (uzbek tilida)")
def show_parts(message):
    user_state[message.chat.id] = "ranges"
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    rows = [
        ["1-10", "11-20"],
        ["21-30", "31-40"],
        ["41-50", "51-58"],
        ["⬅️ Orqaga"]
    ]
    for row in rows:
        markup.row(*[types.KeyboardButton(b) for b in row])
    bot.send_message(message.chat.id, "🎞 Qaysi bo'limlarnilarni ko‘rmoqchisiz?", reply_markup=markup)

# --- Bo‘limni ochish (1-10, 11-20...) ---
@bot.message_handler(func=lambda m: m.text in ["1-10", "11-20", "21-30", "31-40", "41-50", "51-58"])
def open_range(message):
    user_state[message.chat.id] = message.text
    start, end = map(int, message.text.split('-'))

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    buttons = [str(i) for i in range(start, end + 1)]
    for i in range(0, len(buttons), 3):
        markup.row(*[types.KeyboardButton(b) for b in buttons[i:i+3]])
    markup.row(types.KeyboardButton("⬅️ Orqaga"))

    bot.send_message(message.chat.id, f"🎬 {start}–{end}-qismlar:", reply_markup=markup)

# --- Foydalanuvchi raqam tanlaganda (video yuborish) ---
@bot.message_handler(func=lambda m: m.text.isdigit())
def send_video(message):
    part = message.text
    data = load_data()

    if part in data:
        info = data[part]
        try:
            bot.copy_message(
                chat_id=message.chat.id,
                from_chat_id=info["from_chat"],
                message_id=info["msg_id"]
            )
        except:
            bot.send_message(message.chat.id, "⚠️ Videoni yuborishda xatolik yuz berdi.")
    else:
        bot.send_message(message.chat.id, f"📺 {part}-qism hali yuklanmagan.")

# --- Admin bilan bog‘lanish ---
@bot.message_handler(func=lambda m: m.text == "📞 Admin bilan bog‘lanish")
def contact_admin(message):
    bot.send_message(message.chat.id, f"📩 Admin bilan bog‘lanish: {ADMIN_USERNAME}")

# --- Orqaga qaytish ---
@bot.message_handler(func=lambda m: m.text == "⬅️ Orqaga")
def go_back(message):
    state = user_state.get(message.chat.id, "main")
    if state == "ranges":
        start(message)
    elif "-" in state:
        show_parts(message)
    else:
        start(message)

# --- Xabarlar muharriri (faqat admin) ---
@bot.message_handler(func=lambda m: m.text == "🛠 Xabarlar muharriri")
def admin_panel(message):
    if message.chat.id != ADMIN_ID:
        bot.send_message(message.chat.id, "⛔ Siz admin emassiz.")
        return

    bot.send_message(message.chat.id, "Qaysi qismga video joylamoqchisiz? (masalan: 12)")
    upload_state[message.chat.id] = "waiting_for_part"

# --- Admin raqam yuborganda ---
@bot.message_handler(func=lambda m: upload_state.get(m.chat.id) == "waiting_for_part" and m.text.isdigit())
def wait_for_video(message):
    part = int(message.text)
    upload_state[message.chat.id] = part
    bot.send_message(message.chat.id, f"Endi {part}-qism videosini yuboring.")

# --- Admin video yuborganda ---
@bot.message_handler(content_types=['video'])
def save_video(message):
    if message.chat.id != ADMIN_ID:
        return

    part = upload_state.get(message.chat.id)
    if isinstance(part, int):
        data = load_data()
        data[str(part)] = {
            "from_chat": message.chat.id,
            "msg_id": message.message_id
        }
        save_data(data)
        bot.send_message(message.chat.id, f"✅ {part}-qism video saqlandi!")
        upload_state[message.chat.id] = None
    else:
        bot.send_message(message.chat.id, "⚠️ Avval qaysi qismga yuklamoqchi ekanligingizni kiriting!")

# --- Statistika (faqat admin) ---
@bot.message_handler(func=lambda m: m.text == "📊 Statistika")
def show_stats(message):
    if message.chat.id != ADMIN_ID:
        return

    try:
        with open("users.json", "r", encoding="utf-8") as f:
            users = json.load(f)
    except:
        users = {}

    total = len(users)
    text = f"📊 Bot foydalanuvchilari soni: {total}\n\n"
    text += "\n".join([f"👤 {u} — `{uid}`" for uid, u in users.items()])
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# --- Foydalanuvchilarni saqlash (start uchun) ---
def add_user(user_id, username):
    try:
        with open("users.json", "r", encoding="utf-8") as f:
            users = json.load(f)
    except:
        users = {}

    if str(user_id) not in users:
        users[str(user_id)] = username or "NoUsername"
        with open("users.json", "w", encoding="utf-8") as f:
            json.dump(users, f, indent=2, ensure_ascii=False)

@bot.message_handler(commands=['start'])
def add_user_start(message):
    add_user(message.chat.id, message.from_user.username)
    start(message)

# --- Infinity polling cheksiz ishlash ---
print("✅ Bot ishga tushdi...")

while True:
    try:
        bot.infinity_polling(timeout=60, long_polling_timeout=60)
    except Exception as e:
        print(f"Xatolik yuz berdi: {e}. 5 soniyadan keyin qayta ishga tushiriladi.")
        time.sleep(5)
