import os
import json
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# ================== CONFIG ==================
TOKEN = os.getenv("TOKEN")  # من Railway
ADMIN_ID = 5671230085        # حط آيدي حسابك
DATA_FILE = "data.json"

# ================== DATA ==================
def load_data():
    if not os.path.exists(DATA_FILE):
        return {"subjects": {}}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def two_columns(items, prefix):
    keyboard, row = [], []
    for item in items:
        row.append(
            InlineKeyboardButton(item, callback_data=f"{prefix}|{item}")
        )
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    return keyboard

# ================== START ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    data = load_data()["subjects"]

    if not data:
        await update.message.reply_text("⚠️ لا يوجد مواد بعد.")
        return

    keyboard = two_columns(list(data.keys()), "subject")
    await update.message.reply_text(
        "📚 *بوت توجيهي 2009*\n\nاختر المادة:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================== ADMIN ==================
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        return

    keyboard = [
        [
            InlineKeyboardButton("➕ إضافة", callback_data="admin_add"),
            InlineKeyboardButton("🗑 حذف", callback_data="admin_delete")
        ]
    ]
    await update.message.reply_text(
        "🛠 *لوحة الأدمن*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================== BUTTONS ==================
async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = load_data()["subjects"]

    # ---------- رجوع للمواد ----------
    if query.data == "back_subjects":
        await start(query.message, context)
        return

    # ---------- اختيار مادة ----------
    if query.data.startswith("subject|"):
        subject = query.data.split("|")[1]
        context.user_data["subject"] = subject

        units = data.get(subject, {})
        keyboard = two_columns(list(units.keys()), "unit")
        keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="back_subjects")])

        await query.edit_message_text(
            f"📘 *{subject}*\nاختر الوحدة:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # ---------- اختيار وحدة ----------
    elif query.data.startswith("unit|"):
        unit = query.data.split("|")[1]
        context.user_data["unit"] = unit

        subject = context.user_data["subject"]
        lessons = data[subject][unit]

        keyboard = two_columns(list(lessons.keys()), "lesson")
        keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data=f"subject|{subject}")])

        await query.edit_message_text(
            f"📗 *{unit}*\nاختر الدرس:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # ---------- اختيار درس ----------
    elif query.data.startswith("lesson|"):
        lesson = query.data.split("|")[1]
        context.user_data["lesson"] = lesson

        subject = context.user_data["subject"]
        unit = context.user_data["unit"]
        sections = data[subject][unit][lesson]

        keyboard = two_columns(list(sections.keys()), "section")
        keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data=f"unit|{unit}")])

        await query.edit_message_text(
            f"📙 *{lesson}*\nاختر القسم:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # ---------- اختيار قسم ----------
    elif query.data.startswith("section|"):
        section = query.data.split("|")[1]

        subject = context.user_data["subject"]
        unit = context.user_data["unit"]
        lesson = context.user_data["lesson"]

        files = data[subject][unit][lesson][section]

        await query.edit_message_text(
            f"📂 *{section}*\nجاري إرسال الملفات...",
            parse_mode="Markdown"
        )

        if not files:
            await query.message.reply_text("⚠️ لا يوجد ملفات.")
        else:
            for f in files:
                await query.message.reply_document(f)

    # ---------- ADMIN ADD ----------
    elif query.data == "admin_add":
        context.user_data["add_mode"] = True
        await query.message.reply_text(
            "✍️ الصيغة:\n"
            "`مادة`\n"
            "`مادة | وحدة`\n"
            "`مادة | وحدة | درس`\n"
            "`مادة | وحدة | درس | قسم`",
            parse_mode="Markdown"
        )

# ================== ADMIN TEXT ==================
async def admin_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        return

    if not context.user_data.get("add_mode"):
        return

    parts = [p.strip() for p in update.message.text.split("|")]
    data = load_data()

    try:
        if len(parts) == 1:
            data["subjects"][parts[0]] = {}
        elif len(parts) == 2:
            data["subjects"][parts[0]][parts[1]] = {}
        elif len(parts) == 3:
            data["subjects"][parts[0]][parts[1]][parts[2]] = {}
        elif len(parts) == 4:
            data["subjects"][parts[0]][parts[1]][parts[2]][parts[3]] = []

        save_data(data)
        context.user_data.clear()
        await update.message.reply_text("✅ تمت الإضافة بنجاح")

    except:
        await update.message.reply_text("❌ خطأ بالصيغة")

# ================== ADMIN FILE ==================
async def admin_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        return

    if not context.user_data.get("add_mode"):
        return

    try:
        caption = update.message.caption
        parts = [p.strip() for p in caption.split("|")]

        data = load_data()
        data["subjects"][parts[0]][parts[1]][parts[2]][parts[3]].append(
            update.message.document.file_id
        )

        save_data(data)
        context.user_data.clear()
        await update.message.reply_text("📤 تم رفع الملف")

    except:
        await update.message.reply_text("❌ خطأ في اسم القسم أو الصيغة")

# ================== RUN ==================
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, admin_text))
    app.add_handler(MessageHandler(filters.Document.ALL, admin_file))

    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
