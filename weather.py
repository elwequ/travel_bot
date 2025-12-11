"""
Модуль получения погодных данных.
Интеграция с WeatherAPI для получения текущей погоды.
"""

import requests
import logging
from config import WEATHER_API_KEY

logger = logging.getLogger(__name__)


def get_current_weather(lat: float, lon: float) -> str:
    """Получение текущей погоды через WeatherAPI.

    Args:
        lat (float): Широта
        lon (float): Долгота

    Returns:
        str: Отформатированная информация о погоде или сообщение об ошибке

    Raises:
        requests.exceptions.RequestException: При ошибках сетевого запроса
    """
    if not WEATHER_API_KEY:
        return "❌ Погодный сервис не настроен"

    url = "http://api.weatherapi.com/v1/current.json"
    params = {
        'key': WEATHER_API_KEY,
        'q': f"{lat},{lon}",
        'lang': 'ru'
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        logger.info(f"WeatherAPI request: {response.url}")

        if response.status_code == 200:
            data = response.json()

            location = data['location']['name']
            temp = data['current']['temp_c']
            feels_like = data['current']['feelslike_c']
            humidity = data['current']['humidity']
            wind_speed = data['current']['wind_kph']
            description = data['current']['condition']['text']

            weather_text = f"""
🌤️ **Погода в {location}**

🌡️ Температура: {temp}°C
🤔 Ощущается как: {feels_like}°C
📝 {description}
💧 Влажность: {humidity}%
🌬️ Ветер: {wind_speed} км/ч
            """
            return weather_text

        else:
            logger.error(f"WeatherAPI error: {response.status_code} - {response.text}")
            return "❌ Ошибка получения погоды"

    except Exception as e:
        logger.error(f"WeatherAPI exception: {e}")
        return "❌ Ошибка при получении погоды"
