import os
import logging

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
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


# ==========================================
# LOGGING
# ==========================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(_name_)


# ==========================================
# SETTINGS
# ==========================================

TOKEN = os.environ.get("BOT_TOKEN")
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")

WEB_APP_URL = os.environ.get(
    "WEB_APP_URL",
    "https://f10black-design.github.io/provantpersonal-bot/"
)

supabase = None


# ==========================================
# REGISTRATION STATES
# ==========================================

LANGUAGE, NAME, PHONE = range(3)


# ==========================================
# LANGUAGES
# ==========================================

LANGUAGES = {
    "Русский 🇷🇺": "ru",
    "Polski 🇵🇱": "pl",
    "Deutsch 🇩🇪": "de",
    "English 🇬🇧": "en",
}


TEXTS = {
    "ru": {
        "welcome": "Добро пожаловать в PROVANTpersonal!\n\nВыберите язык:",
        "choose_language": "Пожалуйста, выберите язык кнопкой ниже.",
        "name": "Введите ваше имя и фамилию:",
        "phone": "Теперь отправьте свой номер телефона кнопкой ниже:",
        "contact_button": "Отправить номер телефона",
        "wrong_contact": "Пожалуйста, отправьте свой собственный номер телефона кнопкой ниже.",
        "registration_success": (
            "Регистрация успешно отправлена!\n\n"
            "Статус: ожидает подтверждения менеджером."
        ),
        "registration_error": (
            "Не удалось сохранить регистрацию.\n"
            "Попробуйте отправить номер ещё раз."
        ),
        "open_app": "Открыть приложение",
        "cancel": "Регистрация отменена. Чтобы начать заново, нажмите /start.",
        "cancel_button": "Отменить регистрацию",
    },

    "pl": {
        "welcome": "Witamy w PROVANTpersonal!\n\nWybierz język:",
        "choose_language": "Wybierz język za pomocą przycisku poniżej.",
        "name": "Wpisz swoje imię i nazwisko:",
        "phone": "Teraz wyślij swój numer telefonu za pomocą przycisku poniżej:",
        "contact_button": "Wyślij numer telefonu",
        "wrong_contact": "Wyślij swój własny numer telefonu za pomocą przycisku poniżej.",
        "registration_success": (
            "Rejestracja została wysłana!\n\n"
            "Status: oczekuje na zatwierdzenie przez menedżera."
        ),
        "registration_error": (
            "Nie udało się zapisać rejestracji.\n"
            "Spróbuj wysłać numer ponownie."
        ),
        "open_app": "Otwórz aplikację",
        "cancel": "Rejestracja anulowana. Aby rozpocząć ponownie, naciśnij /start.",
        "cancel_button": "Anuluj rejestrację",
    },

    "de": {
        "welcome": "Willkommen bei PROVANTpersonal!\n\nBitte wählen Sie Ihre Sprache:",
        "choose_language": "Bitte wählen Sie eine Sprache über die Schaltfläche unten.",
        "name": "Bitte geben Sie Ihren Vor- und Nachnamen ein:",
        "phone": "Senden Sie jetzt Ihre Telefonnummer über die Schaltfläche unten:",
        "contact_button": "Telefonnummer senden",
        "wrong_contact": "Bitte senden Sie Ihre eigene Telefonnummer über die Schaltfläche unten.",
        "registration_success": (
            "Ihre Registrierung wurde erfolgreich gesendet!\n\n"
            "Status: wartet auf die Bestätigung durch einen Manager."
        ),
        "registration_error": (
            "Die Registrierung konnte nicht gespeichert werden.\n"
            "Bitte versuchen Sie, Ihre Nummer erneut zu senden."
        ),
        "open_app": "App öffnen",
        "cancel": "Registrierung abgebrochen. Zum Neustart drücken Sie /start.",
        "cancel_button": "Registrierung abbrechen",
    },

    "en": {
        "welcome": "Welcome to PROVANTpersonal!\n\nPlease choose your language:",
        "choose_language": "Please choose a language using the button below.",
        "name": "Please enter your first and last name:",
        "phone": "Now send your phone number using the button below:",
        "contact_button": "Send phone number",
        "wrong_contact": "Please send your own phone number using the button below.",
        "registration_success": (
            "Your registration has been submitted successfully!\n\n"
            "Status: waiting for manager approval."
        ),
        "registration_error": (
            "Registration could not be saved.\n"
            "Please try sending your number again."
        ),
        "open_app": "Open application",
        "cancel": "Registration cancelled. Press /start to begin again.",
        "cancel_button": "Cancel registration",
    },
}


# ==========================================
# HELPER
# ==========================================

def get_text(context, key):
    language = context.user_data.get("language", "ru")
    return TEXTS.get(language, TEXTS["ru"])[key]


def get_contact_keyboard(context):
    return ReplyKeyboardMarkup(
        [[KeyboardButton(
            get_text(context, "contact_button"),
            request_contact=True
        )]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


# ==========================================
# START
# ==========================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    context.user_data.clear()

    keyboard = [
        [KeyboardButton("Русский 🇷🇺")],
        [KeyboardButton("Polski 🇵🇱")],
        [KeyboardButton("Deutsch 🇩🇪")],
        [KeyboardButton("English 🇬🇧")],
    ]

    await update.message.reply_text(
        TEXTS["ru"]["welcome"],
        reply_markup=ReplyKeyboardMarkup(
            keyboard,
            resize_keyboard=True,
            one_time_keyboard=True,
        ),
    )

    return LANGUAGE


# ==========================================
# LANGUAGE SELECTION
# ==========================================

async def choose_language(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    selected = update.message.text.strip()

    language = LANGUAGES.get(selected)

    if not language:
        await update.message.reply_text(
            TEXTS["ru"]["choose_language"]
        )
        return LANGUAGE

    context.user_data["language"] = language

    await update.message.reply_text(
        TEXTS[language]["name"],
        reply_markup=ReplyKeyboardRemove(),
    )

    return NAME


# ==========================================
# GET NAME
# ==========================================

async def get_name(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    full_name = update.message.text.strip()

    if len(full_name) < 2:
        await update.message.reply_text(
            get_text(context, "name")
        )
        return NAME

    context.user_data["full_name"] = full_name

    cancel_keyboard = [
        [KeyboardButton(get_text(context, "cancel_button"))]
    ]

    await update.message.reply_text(
        get_text(context, "phone"),
        reply_markup=get_contact_keyboard(context),
    )

    return PHONE


# ==========================================
# INVALID PHONE MESSAGE
# ==========================================

async def remind_phone(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        get_text(context, "wrong_contact"),
        reply_markup=get_contact_keyboard(context),
    )

    return PHONE


# ==========================================
# GET PHONE AND SAVE TO SUPABASE
# ==========================================

async def get_phone(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    contact = update.message.contact
    user = update.effective_user

    if (
        not contact
        or contact.user_id != user.id
    ):
        await update.message.reply_text(
            get_text(context, "wrong_contact"),
            reply_markup=get_contact_keyboard(context),
        )
        return PHONE

    if supabase is None:
        logger.error("Supabase client is not initialized.")

        await update.message.reply_text(
            get_text(context, "registration_error")
        )
        return PHONE

    try:
        employee_data = {
            "telegram_id": user.id,
            "full_name": context.user_data["full_name"],
            "phone": contact.phone_number,
            "language": context.user_data.get("language", "ru"),
            "status": "pending",
        }

        supabase.table("employees").upsert(
            employee_data,
            on_conflict="telegram_id",
        ).execute()

        app_button = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    get_text(context, "open_app"),
                    web_app=WebAppInfo(url=WEB_APP_URL),
                )
            ]
        ])

        await update.message.reply_text(
            get_text(context, "registration_success"),
            reply_markup=ReplyKeyboardRemove(),
        )

        await update.message.reply_text(
            get_text(context, "open_app"),
            reply_markup=app_button,
        )

        logger.info(
            "Registration successful for Telegram ID %s",
            user.id,
        )

        context.user_data.clear()

        return ConversationHandler.END

    except Exception:
        logger.exception("Registration error")

        await update.message.reply_text(
            get_text(context, "registration_error"),
            reply_markup=get_contact_keyboard(context),
        )

        return PHONE


# ==========================================
# CANCEL REGISTRATION
# ==========================================

async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    language = context.user_data.get("language", "ru")

    await update.message.reply_text(
        TEXTS.get(language, TEXTS["ru"])["cancel"],
        reply_markup=ReplyKeyboardRemove(),
    )

    context.user_data.clear()

    return ConversationHandler.END


# ==========================================
# MAIN
# ==========================================

def main():
    global supabase

    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing.")

    if not SUPABASE_URL:
        raise RuntimeError("SUPABASE_URL is missing.")

    if not SUPABASE_KEY:
        raise RuntimeError("SUPABASE_SERVICE_KEY is missing.")

    supabase = create_client(
        SUPABASE_URL,
        SUPABASE_KEY,
    )

    app = Application.builder().token(TOKEN).build()

    registration = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
        ],

        states={
            LANGUAGE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    choose_language,
                ),
            ],

            NAME: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    get_name,
                ),
            ],

            PHONE: [
                MessageHandler(
                    filters.CONTACT,
                    get_phone,
                ),
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    remind_phone,
                ),
            ],
        },

        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("start", start),
        ],

        allow_reentry=True,
    )

    app.add_handler(registration)

    logger.info("PROVANTpersonal bot is starting...")

    app.run_polling()


if _name_ == "_main_":
    main()
