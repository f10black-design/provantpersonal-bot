import os
import logging
from telegram import (
Update,
ReplyKeyboardMarkup,
KeyboardButton,
InlineKeyboardButton,
InlineKeyboardMarkup,
WebAppInfo,
)
from telegram.ext import (
Application,
CommandHandler,
MessageHandler,
ContextTypes,
ConversationHandler,
filters,
)
from supabase import create_client
Logging
logging.basicConfig(
format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
level=logging.INFO,
)
logger = logging.getLogger(name)
Environment variables
TOKEN = os.environ.get("BOT_TOKEN")
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")
WEB_APP_URL = os.environ.get(
"WEB_APP_URL",
"https://f10black-design.github.io/provantpersonal-bot/"
)
if not TOKEN:
raise RuntimeError("BOT_TOKEN is missing")
if not SUPABASE_URL:
raise RuntimeError("SUPABASE_URL is missing")
if not SUPABASE_KEY:
raise RuntimeError("SUPABASE_SERVICE_KEY is missing")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
LANGUAGE, NAME, PHONE = range(3)
TEXTS = {
"ru": {
"choose": "Выберите язык:",
"name": "Введите ваше имя и фамилию:",
"phone": "Отправьте свой номер телефона кнопкой ниже:",
"button": "Отправить номер телефона",
"success": "Регистрация отправлена! Ожидайте подтверждения менеджера.",
"error": "Ошибка регистрации. Попробуйте позже.",
"app": "Открыть приложение",
"cancel": "Регистрация отменена."
},
"pl": {
"choose": "Wybierz język:",
"name": "Wpisz imię i nazwisko:",
"phone": "Wyślij swój numer telefonu przyciskiem poniżej:",
"button": "Wyślij numer telefonu",
"success": "Rejestracja wysłana! Oczekuj na zatwierdzenie przez managera.",
"error": "Błąd rejestracji. Spróbuj ponownie później.",
"app": "Otwórz aplikację",
"cancel": "Rejestracja anulowana."
},
"de": {
"choose": "Sprache auswählen:",
"name": "Vor- und Nachnamen eingeben:",
"phone": "Bitte Telefonnummer mit der Schaltfläche senden:",
"button": "Telefonnummer senden",
"success": "Registrierung gesendet! Bitte auf die Bestätigung warten.",
"error": "Registrierungsfehler. Bitte später erneut versuchen.",
"app": "App öffnen",
"cancel": "Registrierung abgebrochen."
},
"en": {
"choose": "Choose your language:",
"name": "Enter your first and last name:",
"phone": "Send your phone number using the button below:",
"button": "Send phone number",
"success": "Registration submitted! Please wait for manager approval.",
"error": "Registration error. Please try again later.",
"app": "Open application",
"cancel": "Registration cancelled."
}
}
def get_language_keyboard():
keyboard = [
[
InlineKeyboardButton("Русский", callback_data="ru"),
InlineKeyboardButton("Polski", callback_data="pl"),
],
[
InlineKeyboardButton("Deutsch", callback_data="de"),
InlineKeyboardButton("English", callback_data="en"),
],
]
return InlineKeyboardMarkup(keyboard)
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
context.user_data.clear()
await update.message.reply_text(
    "PROVANTpersonal\n\n" + "Выберите язык / Choose language:",
    reply_markup=get_language_keyboard()
)
return LANGUAGE
async def choose_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
query = update.callback_query
await query.answer()
language = query.data
context.user_data["language"] = language

await query.edit_message_text(TEXTS[language]["name"])
return NAME
async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
full_name = update.message.text.strip()
if len(full_name) < 2:
    await update.message.reply_text("Введите корректное имя.")
    return NAME

context.user_data["full_name"] = full_name
language = context.user_data.get("language", "ru")

contact_button = KeyboardButton(
    text=TEXTS[language]["button"],
    request_contact=True
)

keyboard = ReplyKeyboardMarkup(
    [[contact_button]],
    resize_keyboard=True,
    one_time_keyboard=True
)

await update.message.reply_text(
    TEXTS[language]["phone"],
    reply_markup=keyboard
)

return PHONE
async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
language = context.user_data.get("language", "ru")

if not update.message.contact:
    await update.message.
reply_text(TEXTS[language]["phone"])
    return PHONE

contact = update.message.contact

if contact.user_id != update.effective_user.id:
    await update.message.reply_text(
        "Пожалуйста, отправьте собственный номер телефона."
    )
    return PHONE

try:
    data = {
        "telegram_id": update.effective_user.id,
        "full_name": context.user_data["full_name"],
        "phone": contact.phone_number,
        "language": language,
        "status": "pending",
    }

    supabase.table("employees").upsert(
        data,
        on_conflict="telegram_id"
    ).execute()

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                TEXTS[language]["app"],
                web_app=WebAppInfo(url=WEB_APP_URL)
            )
        ]
    ])

    await update.message.reply_text(
        TEXTS[language]["success"],
        reply_markup=keyboard
    )

    context.user_data.clear()
    return ConversationHandler.END

except Exception:
    logger.exception("Registration error")
    await update.message.reply_text(TEXTS[language]["error"])
    return PHONE
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
language = context.user_data.get("language", "ru")
await update.message.reply_text(TEXTS[language]["cancel"])
context.user_data.clear()

return ConversationHandler.END
def main():
app = Application.builder().token(TOKEN).build()
conversation = ConversationHandler(
    entry_points=[CommandHandler("start", start)],
    states={
        LANGUAGE: [
            MessageHandler(filters.StatusUpdate.ALL, start),
        ],
        NAME: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, get_name),
        ],
        PHONE: [
            MessageHandler(filters.CONTACT, get_phone),
            MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone),
        ],
    },
    fallbacks=[CommandHandler("cancel", cancel)],
    allow_reentry=True,
)

app.add_handler(conversation)

logger.info("PROVANTpersonal bot is starting")

app.run_polling()
if name == "main":
main()
