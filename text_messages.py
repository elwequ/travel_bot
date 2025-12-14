"""
Модуль для хранения всех текстовых сообщений бота.
Централизованное хранилище текстов для упрощения поддержки и локализации.
"""

from typing import Dict
from telegram.helpers import escape_markdown as telegram_escape_markdown


class TextMessages:
    """Класс для хранения текстовых сообщений бота."""

    @staticmethod
    def escape_markdown(text: str) -> str:
        """Экранирование специальных символов Markdown."""
        return telegram_escape_markdown(text, version=1)

    @staticmethod
    def get_welcome() -> str:
        """Получение текста приветствия.

        Returns:
            str: Текст приветствия для команды /start
        """
        return """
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

    @staticmethod
    def get_help() -> str:
        """Получение текста помощи.

        Returns:
            str: Текст помощи для команды /help
        """
        return """
📋 *Доступные команды:*

/start - Начать работу
/help - Помощь по командам

📍 *Просто отправь:*
- Геолокацию (скрепка → Местоположение)
- Или название города текстом

*Пример:* "Париж", "Лондон", "Токио"
        """

    @staticmethod
    def get_searching_city(city_name: str) -> str:
        """Получение текста поиска города.

        Args:
            city_name (str): Название искомого города

        Returns:
            str: Текст о поиске информации о городе
        """
        return f"🔍 Ищу информацию о городе: {city_name}..."

    @staticmethod
    def get_location_received() -> str:
        """Получение текста о получении геолокации.

        Returns:
            str: Текст подтверждения получения координат
        """
        return "📍 Получил ваши координаты..."

    @staticmethod
    def get_city_not_found() -> str:
        """Получение текста о ненайденном городе.

        Returns:
            str: Текст ошибки поиска города
        """
        return "❌ Не удалось найти город. Попробуйте уточнить название."

    @staticmethod
    def get_weather_response(
        city_name: str,
        address: str,
        lat: str,
        lon: str,
        weather_info: str
    ) -> str:
        """Форматирование ответа с информацией о городе и погодой.

        Args:
            city_name (str): Название города
            address (str): Полный адрес
            lat (str): Широта
            lon (str): Долгота
            weather_info (str): Информация о погоде

        Returns:
            str: Отформатированный текст ответа
        """
        return f"""
📍 *{city_name}*

🗺️ Адрес: {address}
📡 Координаты: {lat}, {lon}

{weather_info}

*Курсы валют и достопримечательности появятся здесь в следующих обновлениях!*
        """

    @staticmethod
    def get_location_response(
        city: str,
        address: str,
        lat: float,
        lon: float,
        weather_info: str
    ) -> str:
        """Форматирование ответа для геолокации.

        Args:
            city (str): Название города
            address (str): Полный адрес
            lat (float): Широта
            lon (float): Долгота
            weather_info (str): Информация о погоде

        Returns:
            str: Отформатированный текст ответа для геолокации
        """
        return f"""
📍 *Ваше местоположение*

🏙️ Город: {city}
🗺️ Адрес: {address}
📡 Координаты: {lat:.4f}, {lon:.4f}

{weather_info}

*Курсы валют и достопримечательности появятся здесь в следующих обновлениях!*
        """

    @staticmethod
    def get_feature_coming_soon() -> str:
        """Получение текста о будущих функциях.

        Returns:
            str: Текст о планируемых функциях
        """
        return "*Курсы валют и достопримечательности появятся здесь в следующих обновлениях!*"

    @staticmethod
    def get_currency_intro() -> str:
        """Получение текста введения в валютный модуль.

        Returns:
            str: Текст введения
        """
        return """
💱 *Валютный помощник*

Я помогу вам с информацией о валютах:

• Узнать местную валюту
• Конвертировать между валютами
• Узнать текущие курсы

Используйте команды:
/currency - информация о местной валюте
/currency <код> - конвертация в указанную валюту
        """

    @staticmethod
    def get_currency_no_country() -> str:
        """Получение текста при отсутствии информации о стране.

        Returns:
            str: Текст с просьбой указать местоположение
        """
        return """
📍 *Неизвестно ваше местоположение*

Чтобы получить информацию о валютах, сначала отправьте мне:
• Название города
• Или свою геолокацию

После этого я смогу определить местную валюту и помочь с конвертацией.
        """

    @staticmethod
    def get_currency_info(country_code: str, currency_code: str, currency_name: str) -> str:
        """Получение текста информации о местной валюте.

        Args:
            country_code (str): Код страны
            currency_code (str): Код валюты
            currency_name (str): Название валюты

        Returns:
            str: Форматированная информация о валюте
        """
        # Экранируем данные
        country_code_escaped = TextMessages.escape_markdown(country_code)
        currency_code_escaped = TextMessages.escape_markdown(currency_code)
        currency_name_escaped = TextMessages.escape_markdown(currency_name)

        return f"""
🏛️ *Местная валюта*

🌍 Страна: {country_code_escaped}
💰 Валюта: {currency_code_escaped} ({currency_name_escaped})

Для конвертации в другую валюту используйте:
/currency <код_валюты>

Например: /currency USD
        """

    @staticmethod
    def get_currency_conversion(
        amount: float,
        from_currency: str,
        to_currency: str,
        converted_amount: float,
        from_info: Dict[str, str],
        to_info: Dict[str, str]
    ) -> str:
        """Получение текста результата конвертации.

        Args:
            amount (float): Исходная сумма
            from_currency (str): Исходная валюта
            to_currency (str): Целевая валюта
            converted_amount (float): Конвертированная сумма
            from_info (Dict[str, str]): Информация об исходной валюте
            to_info (Dict[str, str]): Информация о целевой валюте

        Returns:
            str: Форматированный результат конвертации
        """
        from_name = from_info.get('name', from_currency) if from_info else from_currency
        to_name = to_info.get('name', to_currency) if to_info else to_currency
        from_symbol = from_info.get('symbol', '') if from_info else ''
        to_symbol = to_info.get('symbol', '') if to_info else ''

        # Экранируем данные
        from_currency_escaped = TextMessages.escape_markdown(from_currency)
        to_currency_escaped = TextMessages.escape_markdown(to_currency)
        from_name_escaped = TextMessages.escape_markdown(from_name)
        to_name_escaped = TextMessages.escape_markdown(to_name)

        # Форматирование чисел
        amount_str = f"{amount:,.2f}".replace(',', ' ').replace('.', ',')
        converted_str = f"{converted_amount:,.2f}".replace(',', ' ').replace('.', ',')

        return f"""
💱 *Конвертация валют*

{from_symbol}{amount_str} {from_currency_escaped} ({from_name_escaped})
⬇️
{to_symbol}{converted_str} {to_currency_escaped} ({to_name_escaped})

*Курс:* 1 {from_currency_escaped} = {converted_amount/amount:.4f} {to_currency_escaped}
        """

    @staticmethod
    def get_currency_error() -> str:
        """Получение текста ошибки валютного сервиса.

        Returns:
            str: Текст ошибки
        """
        return "❌ Ошибка сервиса валют. Попробуйте позже."

    @staticmethod
    def get_currency_unknown(currency_code: str) -> str:
        """Получение текста при неизвестной валюте.

        Args:
            currency_code (str): Код неизвестной валюты

        Returns:
            str: Текст ошибки
        """
        currency_code_escaped = TextMessages.escape_markdown(currency_code)
        return f"❌ Неизвестная валюта: {currency_code_escaped}. Используйте 3-буквенный код (например: USD, EUR, RUB)."

    @staticmethod
    def get_currency_help() -> str:
        """Получение текста помощи по валютным командам.

        Returns:
            str: Текст помощи
        """
        return """
💱 *Помощь по валютным командам*

Доступные команды:
/currency - информация о местной валюте
/currency <код> - конвертация в указанную валюту

Примеры:
/currency - покажет валюту вашей страны
/currency USD - конвертирует местную валюту в доллары
/currency EUR - конвертирует местную валюту в евро

*Коды популярных валют:*
USD - Доллар США
EUR - Евро
GBP - Фунт стерлингов
JPY - Японская иена
RUB - Российский рубль
CNY - Китайский юань
CAD - Канадский доллар
AUD - Австралийский доллар

*Поддерживаются все мировые валюты!*
        """
