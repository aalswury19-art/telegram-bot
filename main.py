# main.py
import json
import os
import time
from typing import Dict, Any, List

import telebot
from telebot import types

# -----------------------
# إعدادات
# -----------------------
BOT_TOKEN = "8256496338:AAF-spjWRjotMoTaWzsZ017ZTIM4wwaDWKQ"
DATA_FILE = "store_data.json"
bot = telebot.TeleBot(BOT_TOKEN)

# -----------------------
# بيانات افتراضية (إذا الملف مش موجود)
# -----------------------
DEFAULT_DATA = {
    "users": {},   # user_id -> {"balance": float, "orders": [order,...]}
    "products": [
        # مثال منتجات (image can be a URL)
        {"id": "p1", "title": "PUBG Mobile تلقائي", "price": 5.0, "image": None, "desc": "شحن تلقائي للحساب"},
        {"id": "p2", "title": "رصيد شحن 10$", "price": 10.0, "image": None, "desc": "رصيد لشحن الحساب"},
        {"id": "p3", "title": "كود سلف 1", "price": 2.5, "image": None, "desc": "كود تفعيل"},
    ],
    "orders": []  # list of orders
}


# -----------------------
# مساعدة: تحميل/حفظ البيانات
# -----------------------
def load_data() -> Dict[str, Any]:
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_DATA, f, ensure_ascii=False, indent=2)
        return DEFAULT_DATA.copy()
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data: Dict[str, Any]):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


data = load_data()


# -----------------------
# أدوات مساعدة
# -----------------------
def ensure_user(user_id: int, first_name: str = ""):
    uid = str(user_id)
    if uid not in data["users"]:
        data["users"][uid] = {"balance": 0.0, "orders": [], "name": first_name}
        save_data(data)


def find_product(pid: str):
    for p in data["products"]:
        if p["id"] == pid:
            return p
    return None


def format_price(p: float) -> str:
    return f"${p:.2f}"


# -----------------------
# لوحة البداية: إنلاين + زر الرد الأسفل
# -----------------------
def start_menus():
    # Inline keyboard (الـ 4 خيارات أعلى الرسالة)
    inline = types.InlineKeyboardMarkup(row_width=2)
    inline.add(
        types.InlineKeyboardButton("🪪 حسابي", callback_data="acc"),
        types.InlineKeyboardButton("🛠️ الدعم الفني", callback_data="support"),
        types.InlineKeyboardButton("ℹ️ المعلومات", callback_data="info"),
        types.InlineKeyboardButton("📞 تواصل معنا", callback_data="contact"),
    )
    # Reply keyboard (زر عرض المنتجات تحت)
    reply = types.ReplyKeyboardMarkup(resize_keyboard=True)
    reply.add(types.KeyboardButton("🛒 عرض المنتجات"))
    return inline, reply


@bot.message_handler(commands=["start"])
def cmd_start(m: types.Message):
    ensure_user(m.from_user.id, m.from_user.first_name or "")
    inline, reply = start_menus()

    # رسالة أولى مع إنلاين (الأزرار الأربعة)
    bot.send_message(
        m.chat.id,
        "🎉 أهلاً بك في *متجر المحترف*!\nاختر أحد الخيارات التالية:",
        parse_mode="Markdown",
        reply_markup=inline
    )

    # رسالة ثانية مع زر عرض المنتجات أسفل الشاشة (ReplyKeyboard)
    time.sleep(0.1)  # صغير فقط لضمان ترتيب الظهور
    bot.send_message(
        m.chat.id,
        "👇 زر عرض المنتجات في الأسفل.",
        reply_markup=reply
    )


# -----------------------
# تعامل مع أزرار إنلاين (الأزرار الأربعة)
# -----------------------
@bot.callback_query_handler(func=lambda c: True)
def on_inline(c: types.CallbackQuery):
    uid = c.from_user.id
    ensure_user(uid, c.from_user.first_name or "")
    if c.data == "acc":
        u = data["users"].get(str(uid), {})
        bal = u.get("balance", 0.0)
        name = u.get("name", "")
        txt = f"🔐 معلومات حسابك:\n\nالاسم: {name}\nالرصيد: {format_price(bal)}\n\nID: `{uid}`"
        bot.answer_callback_query(c.id)
        bot.send_message(c.message.chat.id, txt, parse_mode="Markdown")
    elif c.data == "support":
        bot.answer_callback_query(c.id, "فتح نافذة الدعم...")
        bot.send_message(c.message.chat.id, "🛠 مرحباً! اكتب مشكلتك الآن وسيصلها فريق الدعم.")
    elif c.data == "info":
        bot.answer_callback_query(c.id, "معلومات المتجر")
        bot.send_message(c.message.chat.id, "ℹ️ معلومات عن المتجر:\nنبيع منتجات رقمية وآمنة.")
    elif c.data == "contact":
        bot.answer_callback_query(c.id, "تواصل")
        bot.send_message(c.message.chat.id, "📞 تواصل معنا عبر: @YourContact\nأو اكتب رسالتك هنا.")


# -----------------------
# عرض المنتجات (زر الرد)
# -----------------------
def build_products_keyboard(page=0, per_page=6):
    kb = types.InlineKeyboardMarkup(row_width=2)
    start = page * per_page
    end = start + per_page
    for p in data["products"][start:end]:
        # زر لكل منتج مع callback يحتوي المعرف
        kb.add(types.InlineKeyboardButton(f"{p[  'title'  ]} — {format_price(p[  'price'  ])}",
                                          callback_data=f"view:{p[  'id'  ]}"))
    # أزرار للتنقل (إن لزم)
    if start > 0:
        kb.add(types.InlineKeyboardButton("⬅️ السابق", callback_data=f"page:{page-1}"))
    if end < len(data["products"]):
        kb.add(types.InlineKeyboardButton("التالي ➡️", callback_data=f"page:{page+1}"))
    return kb


@bot.message_handler(func=lambda m: m.text and m.text.strip() == "🛒 عرض المنتجات")
def show_products(m: types.Message):
    ensure_user(m.from_user.id, m.from_user.first_name or "")
    kb = build_products_keyboard(page=0)
    bot.send_message(m.chat.id, "📦 قائمة المنتجات:", reply_markup=kb)


# تعامل مع عرض منتج أو شراء أو صفحات
@bot.callback_query_handler(func=lambda c: c.data and (c.data.startswith("view:") or c.data.startswith("buy:") or c.data.startswith("page:")))
def on_product_callback(c: types.CallbackQuery):
    data_query = c.data
    if data_query.startswith("view:"):
        pid = data_query.split(":", 1)[1]
        product = find_product(pid)
        if not product:
            bot.answer_callback_query(c.id, "المنتج غير موجود")
            return
        txt = f"*{product[  'title'  ]}*\n\n{product.get( desc ,  )}\n\nالسعر: {format_price(product[  'price'  ])}"
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("🛒 اشتري الآن", callback_data=f"buy:{product[ 'id' ]}"))
        kb.add(types.InlineKeyboardButton("🔙 رجوع", callback_data="back_products"))
        bot.answer_callback_query(c.id)
        if product.get("image"):
            bot.send_photo(c.message.chat.id, product["image"], caption=txt, parse_mode="Markdown", reply_markup=kb)
        else:
            bot.send_message(c.message.chat.id, txt, parse_mode="Markdown", reply_markup=kb)

    elif data_query.startswith("buy:"):
        pid = data_query.split(":", 1)[1]
        product = find_product(pid)
        if not product:
            bot.answer_callback_query(c.id, "المنتج غير موجود")
            return
        uid = str(c.from_user.id)
        ensure_user(c.from_user.id, c.from_user.first_name or "")
        # أنشئ أمر مؤقت
        order = {
            "order_id": f"ord{int(time.time())}{uid[-4:]}",
            "user_id": uid,
            "product_id": pid,
            "price": product["price"],
            "status": "pending_payment",
            "created_at": time.time()
        }
        data["orders"].append(order)
        data["users"][uid]["orders"].append(order["order_id"])
        save_data(data)
        bot.answer_callback_query(c.id, "تم إنشاء الطلب — في انتظار الدفع")
        # أرسل تعليمات الدفع (هنا تضع رابط/طريقة شام كاش لاحقًا)
        pay_text = (f"✅ تم إنشاء طلبك: `{order[ order_id ]}`\n"
                    f"المنتج: *{product[ title ]}*\n"
                    f"السعر: {format_price(product[  price  ])}\n\n"
                    "للدفع عبر شام كاش: أرسل رقم السند/معرّف الدفع هنا أو اضغط  أنا دفعت  ثم أرسل رقم المعاملة.\n\n"
                    "زر (أنا دفعت) سيحفظ الطلب كـ  بإنتظار التحقق .")
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("✅ أنا دفعت", callback_data=f"paid:{order[ order_id ]}"))
        bot.send_message(c.message.chat.id, pay_text, parse_mode="Markdown", reply_markup=kb)

    elif data_query.startswith("page:"):
        page = int(data_query.split(":", 1)[1])
        kb = build_products_keyboard(page=page)
        bot.edit_message_reply_markup(chat_id=c.message.chat.id, message_id=c.message.message_id, reply_markup=kb)
        bot.answer_callback_query(c.id)

    elif data_query == "back_products":
        kb = build_products_keyboard(page=0)
        bot.edit_message_text("📦 قائمة المنتجات:", chat_id=c.message.chat.id, message_id=c.message.message_id, reply_markup=kb)
        bot.answer_callback_query(c.id)


# زر "أنا دفعت" — يطالب المستخدم برقم المعاملة
@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("paid:"))
def on_paid(c: types.CallbackQuery):
    order_id = c.data.split(":", 1)[1]
    # احفظ في جلسة مؤقتة بأن المستخدم سيدخل رقم المعاملة
    bot.answer_callback_query(c.id)
    msg = bot.send_message(c.message.chat.id, f"أرسل الآن *رقم المعاملة* لطلب `{order_id}`:", parse_mode="Markdown")
    # ننتظر التالي من المستخدم ونتعامل معه
    bot.register_next_step_handler(msg, handle_transaction_id, order_id)


def handle_transaction_id(m: types.Message, order_id: str):
    tx = m.text.strip()
    # العثور على الطلب
    ord_obj = None
    for o in data["orders"]:
        if o["order_id"] == order_id:
            ord_obj = o
            break
    if not ord_obj:
        bot.send_message(m.chat.id, "الطلب غير موجود أو انتهت صلاحية الطلب.")
        return
    # خزّن رقم المعاملة وعلّق الطلب للتحقق اليدوي
    ord_obj["transaction_id"] = tx
    ord_obj["status"] = "awaiting_verification"
    save_data(data)
    bot.send_message(m.chat.id, f"شكرًا! تم استلام رقم المعاملة `{tx}`. سنتحقق ونعلمك فورًا.", parse_mode="Markdown")


# -----------------------
# بحث بسيط عن اسم منتج
# -----------------------
@bot.message_handler(func=lambda m: m.text and m.text.startswith("بحث "))
def cmd_search(m: types.Message):
    query = m.text[5:].strip()
    if not query:
        bot.send_message(m.chat.id, "اكتب: `بحث <اسم المنتج>`", parse_mode="Markdown")
        return
    results = [p for p in data["products"] if query.lower() in p["title"].lower()]
    if not results:
        bot.send_message(m.chat.id, "لم أجد نتائج.")
        return
    kb = types.InlineKeyboardMarkup()
    for p in results:
        kb.add(types.InlineKeyboardButton(f"{p[  title  ]} — {format_price(p[  price  ])}", callback_data=f"view:{p[  id  ]}"))
    bot.send_message(m.chat.id, f"نتائج البحث عن: {query}", reply_markup=kb)


# -----------------------
# أوامر إدارية بسيطة (لـ صاحب البوت)
# -----------------------
ADMIN_IDS = {7741275208}  # ضع هنا رقمك أو عدداً من الـ IDs كـ int


@bot.message_handler(commands=["addproduct"])
def add_product_cmd(m: types.Message):
    if m.from_user.id not in ADMIN_IDS:
        bot.reply_to(m, "غير مسموح.")
        return
    # طريقة مبسطة: إضافة عبر نص منسق: id|title|price|desc
    parts = m.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(m, "أرسل: /addproduct id|title|price|desc")
        return
    try:
        pid, title, price, desc = parts[1].split("|")
        price = float(price)
    except Exception:
        bot.reply_to(m, "خاطئ التنسيق. استخدم: id|title|price|desc")
        return
    data["products"].append({"id": pid.strip(), "title": title.strip(), "price": price, "image": None, "desc": desc.strip()})
    save_data(data)
    bot.reply_to(m, "تم إضافة المنتج.")


# -----------------------
# Start polling
# -----------------------
if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling()