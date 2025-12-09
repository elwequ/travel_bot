import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from config import BOT_TOKEN
from database import init_db, add_user
from geocoding import safe_geocode, safe_reverse_geocode
from weather import get_current_weather

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Описание логики команды /start"""
    user = update.effective_user
    # Добавляем пользователя в БД
    add_user(user.id, user.username, user.first_name, user.last_name)

    welcome_text = """
👋 Привет, путешественник!

Я помогу тебе с полезной информацией о любом городе:

📍 *Отправь мне свою геолокацию*
   или
🏙️ *Напиши название города*

И я пришлю:
• 🌤️ Погоду
• 💰 Курсы валют  
• 🏛️ Достопримечательности
• 🗺️ И многое другое!

Начнем наше путешествие!
    """
    await update.message.reply_text(welcome_text, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Описание логики команды /help"""
    help_text = """
📋 *Доступные команды:*

/start - Начать работу
/help - Помощь по командам

📍 *Просто отправь:*
- Геолокацию (скрепка → Местоположение)
- Или название города текстом

*Пример:* "Париж", "Лондон", "Токио"
    """
    await update.message.reply_text(help_text, parse_mode='Markdown')



async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Описание логики ответа на текстовые сообщения (не команды)
       пользователя бота"""
    user = update.effective_user
    city_name = update.message.text

    # Сохраняем пользователя в БД
    add_user(user.id, user.username, user.first_name, user.last_name)

    await update.message.reply_text(f"🔍 Ищу информацию о городе: {city_name}...")

    # Геокодирование города
    lat, lon, address = safe_geocode(city_name)

    if lat and lon:
        # Получаем погоду
        weather_info = get_current_weather(lat, lon)

        response_text = f"""
📍 *{city_name}*

🗺️ Адрес: {address}
📡 Координаты: {lat}, {lon}

{weather_info}

*Курсы валют и достопримечательности появятся здесь в следующих обновлениях!*
        """
        await update.message.reply_text(response_text, parse_mode='Markdown')
    else:
        await update.message.reply_text("❌ Не удалось найти город. Попробуйте уточнить название.")


async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Описание процесса обработки и работы с данными типа 'геолокация'"""
    user = update.effective_user
    location = update.message.location
    lat = location.latitude
    lon = location.longitude

    # Сохраняем пользователя в БД
    add_user(user.id, user.username, user.first_name, user.last_name)

    await update.message.reply_text(f"📍 Получил ваши координаты...")

    # Обратное геокодирование
    city, address = safe_reverse_geocode(lat, lon)

    # Получаем погоду
    weather_info = get_current_weather(lat, lon)

    response_text = f"""
📍 *Ваше местоположение*

🏙️ Город: {city}
🗺️ Адрес: {address}
📡 Координаты: {lat:.4f}, {lon:.4f}

{weather_info}

*Курсы валют и достопримечательности появятся здесь в следующих обновлениях!*
    """
    await update.message.reply_text(response_text, parse_mode='Markdown')


def main():
    """Основная функция для запуска бота"""
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()

    init_db()

    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(MessageHandler(filters.LOCATION, handle_location))

    # Запускаем бота
    print("🤖 Бот запущен...")
    application.run_polling()


if __name__ == '__main__':
    main()
