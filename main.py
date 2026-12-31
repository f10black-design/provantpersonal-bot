import os
import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    ConversationHandler,
    filters,
)
from supabase import create_client

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ["BOT_TOKEN"]
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

NAME, PHONE = range(2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Добро пожаловать в PROVANTpersonal!\n\n"
        "Для регистрации напишите ваше имя и фамилию:"
    )
    return NAME

async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["full_name"] = update.message.text.strip()

    keyboard = [[KeyboardButton("Отправить номер телефона", request_contact=True)]]

    await update.message.reply_text(
        "Теперь отправьте ваш номер телефона:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard, resize_keyboard=True, one_time_keyboard=True
        ),
    )
    return PHONE

async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    contact = update.message.contact

    if not contact or contact.user_id != update.effective_user.id:
        await update.message.reply_text(
            "Пожалуйста, отправьте свой номер кнопкой ниже."
        )
        return PHONE

    try:
        supabase.table("employees").upsert(
            {
                "telegram_id": update.effective_user.id,
                "full_name": context.user_data["full_name"],
                "phone": contact.phone_number,
                "language": "ru",
                "status": "pending",
            },
            on_conflict="telegram_id",
        ).execute()

        await update.message.reply_text(
            "Регистрация успешно отправлена!\n\n"
            "Статус: ожидает подтверждения менеджером.",
            reply_markup=ReplyKeyboardMarkup(
                [["/start"]], resize_keyboard=True
            ),
        )
    except Exception:
        logging.exception("Registration error")
        await update.message.reply_text(
            "Ошибка регистрации. Попробуйте позже."
        )

    return ConversationHandler.END

def main():
    app = Application.builder().token(TOKEN).build()

    registration = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)
            ],
            PHONE: [
                MessageHandler(filters.CONTACT, get_phone)
            ],
        },
        fallbacks=[CommandHandler("start", start)],
    )

    app.add_handler(registration)
    app.run_polling()

if __name__ == "__main__":
    main()