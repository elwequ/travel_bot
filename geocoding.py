"""
Модуль геокодирования.
Преобразование названий городов в координаты и обратно.
"""

import requests
import logging
from typing import Optional, Tuple, Dict, Any

logger = logging.getLogger(__name__)

# Добавляем User-Agent
HEADERS = {
    'User-Agent': 'TravelBot/1.0 (https://t.me/your_bot; your@email.com)'
}


def geocode_city(city_name: str) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
    """Преобразование названия города в координаты.

    Args:
        city_name (str): Название города для поиска

    Returns:
        Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
            Кортеж (широта, долгота, адрес, код страны) или (None, None, None, None) при ошибке

    Raises:
        requests.exceptions.RequestException: При ошибках сетевого запроса
    """
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        'q': city_name,
        'format': 'json',
        'limit': 1,
        'accept-language': 'ru'
    }

    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        logger.info(f"Geocoding request: {response.url}")
        logger.info(f"Response status: {response.status_code}")

        if response.status_code != 200:
            logger.error(f"HTTP error: {response.status_code}")
            return None, None, None, None

        data = response.json()
        logger.info(f"Geocoding response: {data}")

        if data:
            lat = data[0]['lat']
            lon = data[0]['lon']
            address = data[0]['display_name']

            # Извлекаем код страны
            country_code = data[0].get('address', {}).get('country_code', '').upper()

            return lat, lon, address, country_code
        else:
            logger.warning(f"City not found: {city_name}")
            return None, None, None, None

    except Exception as e:
        logger.error(f"Geocoding error: {e}")
        logger.error(f"Response text: {getattr(response, 'text', 'No response')}")
        return None, None, None, None


def reverse_geocode(lat: float, lon: float) -> Tuple[str, str, Optional[str]]:
    """Преобразование координат в адрес.

    Args:
        lat (float): Широта
        lon (float): Долгота

    Returns:
        Tuple[str, str, Optional[str]]: Кортеж (город, адрес, код страны)

    Raises:
        requests.exceptions.RequestException: При ошибках сетевого запроса
    """
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        'lat': lat,
        'lon': lon,
        'format': 'json',
        'accept-language': 'ru',
        'zoom': 18
    }

    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        logger.info(f"Reverse geocoding request: {response.url}")
        logger.info(f"Response status: {response.status_code}")

        if response.status_code != 200:
            logger.error(f"HTTP error: {response.status_code}")
            return "Неизвестный город", "Неизвестный адрес", None

        data = response.json()
        logger.info(f"Reverse geocoding response: {data}")

        if 'address' in data:
            address = data.get('display_name', 'Неизвестный адрес')

            address_data = data.get('address', {})
            city = (address_data.get('city') or
                    address_data.get('town') or
                    address_data.get('village') or
                    address_data.get('municipality') or
                    "Неизвестный город")

            # Извлекаем код страны
            country_code = address_data.get('country_code', '').upper()

            return city, address, country_code
        else:
            logger.warning(f"Reverse geocoding failed for coordinates: {lat}, {lon}")
            return "Неизвестный город", "Неизвестный адрес", None

    except Exception as e:
        logger.error(f"Reverse geocoding error: {e}")
        logger.error(f"Response text: {getattr(response, 'text', 'No response')}")
        return "Неизвестный город", "Неизвестный адрес", None


def safe_geocode(city_name: str) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
    """Геокодирование.

    Args:
        city_name (str): Название города для поиска

    Returns:
        Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
            Кортеж (широта, долгота, адрес, код страны) или (None, None, None, None) при ошибке
    """
    return geocode_city(city_name)


def safe_reverse_geocode(lat: float, lon: float) -> Tuple[str, str, Optional[str]]:
    """Обратное геокодирование.

    Args:
        lat (float): Широта
        lon (float): Долгота

    Returns:
        Tuple[str, str, Optional[str]]: Кортеж (город, адрес, код страны)
    """
    return reverse_geocode(lat, lon)
