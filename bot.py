"""
Главный модуль Telegram бота.
Обработка команд и сообщений, управление основным потоком работы бота.
"""

import logging
from typing import cast
from telegram import Update, Message
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    filters, 
    ContextTypes
)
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


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка команды /start.

    Args:
        update (Update): Объект обновления от Telegram
        context (ContextTypes.DEFAULT_TYPE): Контекст выполнения команды

    Raises:
        telegram.error.TelegramError: При ошибках отправки сообщения
    """
    user = update.effective_user
    if user:
        db_handler.add_user(user.id, user.username, user.first_name, user.last_name)

    welcome_text = TextMessages.get_welcome()
    await update.message.reply_text(welcome_text, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка команды /help.

    Args:
        update (Update): Объект обновления от Telegram
        context (ContextTypes.DEFAULT_TYPE): Контекст выполнения команды

    Raises:
        telegram.error.TelegramError: При ошибках отправки сообщения
    """
    help_text = TextMessages.get_help()
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка текстовых сообщений пользователя.

    Args:
        update (Update): Объект обновления от Telegram
        context (ContextTypes.DEFAULT_TYPE): Контекст выполнения команды

    Raises:
        telegram.error.TelegramError: При ошибках отправки сообщения
    """
    city_name = cast(Message, update.message).text

    await update.message.reply_text(
        TextMessages.get_searching_city(city_name)
    )

    lat, lon, address = safe_geocode(city_name)

    if lat and lon:
        weather_info = get_current_weather(float(lat), float(lon))

        response_text = TextMessages.get_weather_response(
            city_name, address, lat, lon, weather_info
        )
        await update.message.reply_text(response_text, parse_mode='Markdown')
    else:
        await update.message.reply_text(
            TextMessages.get_city_not_found()
        )


async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка геолокации пользователя.

    Args:
        update (Update): Объект обновления от Telegram
        context (ContextTypes.DEFAULT_TYPE): Контекст выполнения команды

    Raises:
        telegram.error.TelegramError: При ошибках отправки сообщения
    """
    location = cast(Message, update.message).location
    lat = location.latitude
    lon = location.longitude

    await update.message.reply_text(
        TextMessages.get_location_received()
    )

    city, address = safe_reverse_geocode(lat, lon)

    weather_info = get_current_weather(lat, lon)

    response_text = TextMessages.get_location_response(
        city, address, lat, lon, weather_info
    )
    await update.message.reply_text(response_text, parse_mode='Markdown')


def main() -> None:
    """Основная функция для запуска бота.

    Raises:
        ValueError: При отсутствии BOT_TOKEN
        RuntimeError: При ошибках запуска приложения
    """
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не установлен. Проверьте файл .env")

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(MessageHandler(filters.LOCATION, handle_location))

    print("🤖 Бот запущен...")
    application.run_polling()


if __name__ == '__main__':
    main()
