import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from config import BOT_TOKEN
from database import db_handler
from geocoding import safe_geocode, safe_reverse_geocode
from weather import get_current_weather
from text_messages import TextMessages

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Описание логики команды /start"""
    user = update.effective_user
    # Добавляем пользователя в БД
    db_handler.add_user(user.id, user.username, user.first_name, user.last_name)

    welcome_text = TextMessages.get_welcome()
    await update.message.reply_text(welcome_text, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Описание логики команды /help"""
    help_text = TextMessages.get_help()
    await update.message.reply_text(help_text, parse_mode='Markdown')



async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Описание логики ответа на текстовые сообщения (не команды)
       пользователя бота"""
    city_name = update.message.text

    await update.message.reply_text(
        TextMessages.get_searching_city(city_name)
    )

    # Геокодирование города
    lat, lon, address = safe_geocode(city_name)

    if lat and lon:
        # Получаем погоду
        weather_info = get_current_weather(lat, lon)

        response_text = TextMessages.get_weather_response(
            city_name, address, lat, lon, weather_info
        )
        await update.message.reply_text(response_text, parse_mode='Markdown')
    else:
        await update.message.reply_text(
            TextMessages.get_city_not_found()
        )


async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Описание процесса обработки и работы с данными типа 'геолокация'"""
    location = update.message.location
    lat = location.latitude
    lon = location.longitude

    await update.message.reply_text(
        TextMessages.get_location_received()
    )

    # Обратное геокодирование
    city, address = safe_reverse_geocode(lat, lon)

    # Получаем погоду
    weather_info = get_current_weather(lat, lon)

    response_text = TextMessages.get_location_response(
        city, address, lat, lon, weather_info
    )
    await update.message.reply_text(response_text, parse_mode='Markdown')


def main():
    """Основная функция для запуска бота"""
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()

    # Инициализация БД уже выполнена в конструкторе DatabaseHandler
    # БД готова к работе через db_handler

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
