import requests
import logging
import time

logger = logging.getLogger(__name__)

# Добавляем User-Agent как требует Nominatim
HEADERS = {
    'User-Agent': 'TravelBot/1.0 (https://t.me/your_bot; your@email.com)'
}


def geocode_city(city_name):
    """Преобразование название города в координаты"""
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        'q': city_name,
        'format': 'json',
        'limit': 1,
        'accept-language': 'ru'  # Добавляем русский язык
    }

    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        logger.info(f"Geocoding request: {response.url}")
        logger.info(f"Response status: {response.status_code}")

        # Проверяем успешность запроса
        if response.status_code != 200:
            logger.error(f"HTTP error: {response.status_code}")
            return None, None, None

        data = response.json()
        logger.info(f"Geocoding response: {data}")

        if data:
            lat = data[0]['lat']
            lon = data[0]['lon']
            address = data[0]['display_name']
            return lat, lon, address
        else:
            logger.warning(f"City not found: {city_name}")
            return None, None, None

    except Exception as e:
        logger.error(f"Geocoding error: {e}")
        logger.error(f"Response text: {getattr(response, 'text', 'No response')}")
        return None, None, None


def reverse_geocode(lat, lon):
    """Преобразование координат в адрес"""
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        'lat': lat,
        'lon': lon,
        'format': 'json',
        'accept-language': 'ru',  # Русский язык
        'zoom': 18  # Более детальный адрес
    }

    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        logger.info(f"Reverse geocoding request: {response.url}")
        logger.info(f"Response status: {response.status_code}")

        if response.status_code != 200:
            logger.error(f"HTTP error: {response.status_code}")
            return "Неизвестный город", "Неизвестный адрес"

        data = response.json()
        logger.info(f"Reverse geocoding response: {data}")

        if 'address' in data:
            address = data.get('display_name', 'Неизвестный адрес')

            # Пробуем получить город разными способами
            address_data = data.get('address', {})
            city = (address_data.get('city') or
                    address_data.get('town') or
                    address_data.get('village') or
                    address_data.get('municipality') or
                    "Неизвестный город")

            return city, address
        else:
            logger.warning(f"Reverse geocoding failed for coordinates: {lat}, {lon}")
            return "Неизвестный город", "Неизвестный адрес"

    except Exception as e:
        logger.error(f"Reverse geocoding error: {e}")
        logger.error(f"Response text: {getattr(response, 'text', 'No response')}")
        return "Неизвестный город", "Неизвестный адрес"


# Добавляем задержку между запросами чтобы не превышать лимиты
def safe_geocode(city_name):
    """Безопасное геокодирование с задержкой"""
    time.sleep(1)  # Задержка 1 секунда между запросами
    return geocode_city(city_name)


def safe_reverse_geocode(lat, lon):
    """Безопасное обратное геокодирование с задержкой"""
    time.sleep(1)  # Задержка 1 секунда между запросами
    return reverse_geocode(lat, lon)
