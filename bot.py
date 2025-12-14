"""
Главный модуль Telegram бота.
Обработка команд и сообщений, управление основным потоком работы бота.
"""

import logging
from typing import cast, Optional
from telegram import Update, Message
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    CallbackContext
)
from config import BOT_TOKEN
from database import db_handler
from geocoding import safe_geocode, safe_reverse_geocode
from weather import get_current_weather
from text_messages import TextMessages
from currency import (
    get_country_currency,
    convert_currency,
    get_currency_info,
    CurrencyAPIError
)

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Создаем логгер для текущего модуля
logger = logging.getLogger(__name__)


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
    logger.info(f"Получено название города: {city_name}")

    await update.message.reply_text(
        TextMessages.get_searching_city(city_name)
    )

    lat, lon, address, country_code = safe_geocode(city_name)
    logger.info(f"Геокодирование: город={city_name}, широта={lat}, долгота={lon}, страна={country_code}")

    if lat and lon:
        # Сохраняем страну пользователя СРАЗУ после получения
        if country_code and update.effective_user:
            logger.info(f"Сохранение страны {country_code} для пользователя {update.effective_user.id}")
            success = db_handler.update_user_country(update.effective_user.id, country_code)
            logger.info(f"Результат сохранения страны: {success}")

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
    logger.info(f"Получена геолокация: широта={lat}, долгота={lon}")

    await update.message.reply_text(
        TextMessages.get_location_received()
    )

    city, address, country_code = safe_reverse_geocode(lat, lon)
    logger.info(f"Обратное геокодирование: город={city}, страна={country_code}")

    # Сохраняем страну пользователя СРАЗУ после получения
    if country_code and update.effective_user:
        logger.info(f"Сохранение страны {country_code} для пользователя {update.effective_user.id}")
        success = db_handler.update_user_country(update.effective_user.id, country_code)
        logger.info(f"Результат сохранения страны: {success}")

    weather_info = get_current_weather(lat, lon)

    response_text = TextMessages.get_location_response(
        city, address, lat, lon, weather_info
    )
    await update.message.reply_text(response_text, parse_mode='Markdown')


async def currency_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка команды /currency.

    Args:
        update (Update): Объект обновления от Telegram
        context (ContextTypes.DEFAULT_TYPE): Контекст выполнения команды

    Raises:
        telegram.error.TelegramError: При ошибках отправки сообщения
    """
    user = update.effective_user
    if not user:
        return

    logger.info(f"Пользователь {user.id} вызвал команду /currency с аргументами: {context.args}")

    try:
        # Сначала убедимся, что пользователь есть в базе
        user_info = db_handler.get_user(user.id)
        if not user_info:
            # Добавляем пользователя, если его нет
            logger.info(f"Пользователь {user.id} не найден, добавляем в базу")
            db_handler.add_user(user.id, user.username, user.first_name, user.last_name)

        # Получаем код страны пользователя
        country_code = db_handler.get_user_country(user.id)
        logger.info(f"Для пользователя {user.id} получена страна из БД: {country_code}")

    except Exception as e:
        logger.error(f"Database error in currency_command: {e}")
        await update.message.reply_text(
            "❌ Ошибка базы данных. Пожалуйста, сначала отправьте название города или геолокацию.",
            parse_mode='Markdown'
        )
        return

    # Если страна неизвестна
    if not country_code:
        logger.warning(f"Страна не найдена для пользователя {user.id}")
        await update.message.reply_text(
            TextMessages.get_currency_no_country(),
            parse_mode='Markdown'
        )
        return

    # Получаем аргументы команды
    args = context.args

    # Если нет аргументов - показываем информацию о местной валюте
    if not args:
        try:
            logger.info(f"Получение валюты для страны {country_code}")
            currency_code, currency_name = get_country_currency(country_code)
            logger.info(f"Получена валюта: код={currency_code}, название={currency_name}")

            if not currency_code or not currency_name:
                logger.warning(f"Не удалось определить валюту для страны {country_code}")
                await update.message.reply_text(
                    "❌ Не удалось определить валюту для вашей страны.",
                    parse_mode='Markdown'
                )
                return

            response_text = ""
            try:
                response_text = TextMessages.get_currency_info(
                    country_code, currency_code, currency_name
                )
                await update.message.reply_text(response_text, parse_mode='Markdown')
            except Exception as e:
                logger.error(f"Currency command error: {e}")
                logger.error(f"Response text that caused error: {response_text}")
                # Пробуем отправить без Markdown
                await update.message.reply_text(response_text, parse_mode=None)

        except CurrencyAPIError as e:
            logger.error(f"Currency API error: {e}")
            await update.message.reply_text(
                TextMessages.get_currency_error(),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Currency command error: {e}")
            await update.message.reply_text(
                TextMessages.get_currency_error(),
                parse_mode='Markdown'
            )

    # Если есть аргумент - конвертируем
    else:
        target_currency = args[0].upper()

        # Проверяем формат валюты (3 буквы)
        if len(target_currency) != 3 or not target_currency.isalpha():
            await update.message.reply_text(
                TextMessages.get_currency_unknown(target_currency),
                parse_mode='Markdown'
            )
            return

        try:
            # Получаем местную валюту
            logger.info(f"Получение местной валюты для страны {country_code}")
            local_currency_code, local_currency_name = get_country_currency(country_code)

            if not local_currency_code:
                logger.warning(f"Не удалось определить местную валюту для страны {country_code}")
                await update.message.reply_text(
                    "❌ Не удалось определить местную валюту.",
                    parse_mode='Markdown'
                )
                return

            # Получаем информацию о валютах
            local_currency_info = get_currency_info(local_currency_code)
            target_currency_info = get_currency_info(target_currency)

            if not target_currency_info:
                logger.warning(f"Неизвестная целевая валюта: {target_currency}")
                await update.message.reply_text(
                    TextMessages.get_currency_unknown(target_currency),
                    parse_mode='Markdown'
                )
                return

            # Конвертируем (по умолчанию 1 единица местной валюты)
            amount = 1.0
            converted_amount = convert_currency(amount, local_currency_code, target_currency)

            if converted_amount is None:
                logger.error(f"Конвертация не удалась: {local_currency_code} -> {target_currency}")
                await update.message.reply_text(
                    TextMessages.get_currency_error(),
                    parse_mode='Markdown'
                )
                return

            response_text = ""
            try:
                response_text = TextMessages.get_currency_conversion(
                    amount,
                    local_currency_code,
                    target_currency,
                    converted_amount,
                    local_currency_info,
                    target_currency_info
                )
                await update.message.reply_text(response_text, parse_mode='Markdown')
            except Exception as e:
                logger.error(f"Currency conversion error: {e}")
                logger.error(f"Response text that caused error: {response_text}")
                # Пробуем отправить без Markdown
                await update.message.reply_text(response_text, parse_mode=None)

        except CurrencyAPIError as e:
            logger.error(f"Currency API error: {e}")
            await update.message.reply_text(
                TextMessages.get_currency_error(),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Currency conversion error: {e}")
            await update.message.reply_text(
                TextMessages.get_currency_error(),
                parse_mode='Markdown'
            )


async def currency_help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка команды /currency_help.

    Args:
        update (Update): Объект обновления от Telegram
        context (ContextTypes.DEFAULT_TYPE): Контекст выполнения команды

    Raises:
        telegram.error.TelegramError: При ошибках отправки сообщения
    """
    help_text = TextMessages.get_currency_help()
    await update.message.reply_text(help_text, parse_mode='Markdown')


def main() -> None:
    """Основная функция для запуска бота.

    Raises:
        ValueError: При отсутствии BOT_TOKEN
        RuntimeError: При ошибках запуска приложения
    """
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не установлен. Проверьте файл .env")

    application = Application.builder().token(BOT_TOKEN).build()

    # Основные команды
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))

    # Валютные команды
    application.add_handler(CommandHandler("currency", currency_command))
    application.add_handler(CommandHandler("currency_help", currency_help_command))

    # Обработчики сообщений
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(MessageHandler(filters.LOCATION, handle_location))

    print("🤖 Бот запущен...")
    application.run_polling()


if __name__ == '__main__':
    main()
