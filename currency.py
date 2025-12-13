"""
Модуль для работы с валютами.
Получение информации о валютах и курсах обмена.
"""

import requests
import logging
import time
from typing import Optional, Dict, Any, Tuple, List
from config import EXCHANGE_RATE_API_KEY

logger = logging.getLogger(__name__)

# Кэш для хранения информации о поддерживаемых валютах
_CURRENCY_CACHE: Optional[Dict[str, Dict[str, str]]] = None
_CURRENCY_CACHE_TIMESTAMP: float = 0
_CURRENCY_CACHE_TTL: int = 86400  # 24 часа в секундах


class CurrencyAPIError(Exception):
    """Исключение для ошибок API валют."""
    pass


def _fetch_supported_currencies_from_api() -> Dict[str, Dict[str, str]]:
    """Получение списка поддерживаемых валют из API.

    Returns:
        Dict[str, Dict[str, str]]: Словарь с информацией о валютах {код: {name: название}}

    Raises:
        CurrencyAPIError: При ошибках получения данных
    """
    if not EXCHANGE_RATE_API_KEY:
        logger.error("EXCHANGE_RATE_API_KEY не настроен")
        raise CurrencyAPIError("Сервис обмена валют не настроен")

    url = f"https://v6.exchangerate-api.com/v6/{EXCHANGE_RATE_API_KEY}/codes"

    try:
        response = requests.get(url, timeout=10)
        logger.info(f"Currency codes API request: {response.url}")

        if response.status_code == 200:
            data = response.json()

            if data.get('result') == 'success':
                supported_codes = data.get('supported_codes', [])
                currencies = {}

                for code_info in supported_codes:
                    if len(code_info) >= 2:
                        currency_code = code_info[0]
                        currency_name = code_info[1]
                        currencies[currency_code] = {
                            'code': currency_code,
                            'name': currency_name,
                            'symbol': _get_currency_symbol(currency_code)
                        }

                logger.info(f"Загружено {len(currencies)} валют из API")
                return currencies
            else:
                logger.error(f"Currency codes API error: {data.get('error-type', 'Unknown error')}")
                raise CurrencyAPIError("Ошибка получения списка валют")
        else:
            logger.error(f"Currency codes API HTTP error: {response.status_code}")
            raise CurrencyAPIError("Ошибка подключения к сервису валют")

    except Exception as e:
        logger.error(f"Currency codes API exception: {e}")
        raise CurrencyAPIError(f"Ошибка при получении списка валют: {e}")


def _get_currency_symbol(currency_code: str) -> str:
    """Получение символа валюты по её коду.

    Args:
        currency_code (str): Код валюты (3 буквы)

    Returns:
        str: Символ валюты или пустая строка если неизвестен
    """
    # База символов для самых популярных валют (для форматирования)
    symbol_db = {
        'USD': '$', 'EUR': '€', 'GBP': '£', 'JPY': '¥', 'CNY': '¥',
        'RUB': '₽', 'INR': '₹', 'CAD': 'C$', 'AUD': 'A$', 'CHF': 'CHF',
        'TRY': '₺', 'BRL': 'R$', 'MXN': '$', 'KRW': '₩', 'HKD': 'HK$',
        'SGD': 'S$', 'NZD': 'NZ$', 'SEK': 'kr', 'NOK': 'kr', 'DKK': 'kr',
        'ZAR': 'R', 'PLN': 'zł', 'THB': '฿', 'IDR': 'Rp', 'PHP': '₱',
        'MYR': 'RM', 'HUF': 'Ft', 'CZK': 'Kč', 'ILS': '₪'
    }
    return symbol_db.get(currency_code.upper(), '')


def _get_cached_currencies() -> Dict[str, Dict[str, str]]:
    """Получение кэшированного списка валют.

    Returns:
        Dict[str, Dict[str, str]]: Словарь с информацией о валютах

    Raises:
        CurrencyAPIError: При ошибках получения данных
    """
    global _CURRENCY_CACHE, _CURRENCY_CACHE_TIMESTAMP

    current_time = time.time()

    # Если кэш пустой или устарел
    if (_CURRENCY_CACHE is None or
            (current_time - _CURRENCY_CACHE_TIMESTAMP) > _CURRENCY_CACHE_TTL):

        try:
            _CURRENCY_CACHE = _fetch_supported_currencies_from_api()
            _CURRENCY_CACHE_TIMESTAMP = current_time
            logger.info("Кэш валют обновлен")
        except CurrencyAPIError:
            # Если API недоступен, но кэш уже есть - используем старый кэш
            if _CURRENCY_CACHE is not None:
                logger.warning("API недоступен, использую старый кэш валют")
                return _CURRENCY_CACHE
            else:
                raise

    return _CURRENCY_CACHE


def get_country_currency(country_code: str) -> Tuple[Optional[str], Optional[str]]:
    """Получение валюты страны по её коду с повторными попытками.

    Args:
        country_code (str): Двухбуквенный код страны (например, 'RU', 'US')

    Returns:
        Tuple[Optional[str], Optional[str]]: (код валюты, название валюты) или (None, None) при ошибке

    Raises:
        CurrencyAPIError: При ошибках получения данных
    """
    if not country_code:
        return None, None

    url = f"https://restcountries.com/v3.1/alpha/{country_code.lower()}"

    # Параметры для повторных попыток
    max_retries = 3
    timeout_seconds = 15  # Увеличенный тайм-аут для медленных ответов

    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=timeout_seconds)
            logger.info(f"Country API request (попытка {attempt + 1}): {response.url}")

            if response.status_code == 200:
                data = response.json()
                if data and isinstance(data, list) and len(data) > 0:
                    country_data = data[0]
                    currencies = country_data.get('currencies', {})

                    if currencies:
                        # Берем первую валюту (в большинстве стран одна)
                        currency_code = list(currencies.keys())[0]
                        currency_name = currencies[currency_code].get('name', '')
                        logger.info(f"Найдена валюта для {country_code}: {currency_code} - {currency_name}")
                        return currency_code, currency_name
                logger.warning(f"Не удалось получить валюту для страны {country_code}: данные неполные")
                return None, None

            elif response.status_code == 404:
                logger.warning(f"Страна с кодом {country_code} не найдена в API")
                return None, None
            else:
                logger.warning(f"Country API HTTP error {response.status_code} для {country_code}")

        except requests.exceptions.Timeout:
            logger.warning(f"Тайм-аут при запросе к API страны {country_code} (попытка {attempt + 1})")
            if attempt == max_retries - 1:  # Если это последняя попытка
                logger.error(f"Все {max_retries} попытки получения валюты для {country_code} завершились тайм-аутом")
                raise CurrencyAPIError(f"Сервис определения валюты временно недоступен. Попробуйте позже.")

            # Ждем перед повторной попыткой
            wait_time = 2 * (attempt + 1)
            logger.info(f"Ожидание {wait_time} секунд перед повторной попыткой...")
            time.sleep(wait_time)

        except requests.exceptions.ConnectionError as e:
            logger.error(f"Ошибка соединения с API стран: {e}")
            if attempt == max_retries - 1:
                raise CurrencyAPIError(f"Нет соединения с сервисом валют. Проверьте интернет.")
            time.sleep(2)

        except Exception as e:
            logger.error(f"Country API error для {country_code}: {e}")
            raise CurrencyAPIError(f"Ошибка получения валюты страны: {e}")

    # Если все попытки исчерпаны
    return None, None


def get_exchange_rates(base_currency: str = "USD") -> Optional[Dict[str, float]]:
    """Получение текущих курсов валют.

    Args:
        base_currency (str): Базовая валюта (по умолчанию USD)

    Returns:
        Optional[Dict[str, float]]: Словарь с курсами {валюта: курс} или None при ошибке

    Raises:
        CurrencyAPIError: При ошибках API или отсутствии ключа
    """
    if not EXCHANGE_RATE_API_KEY:
        logger.error("EXCHANGE_RATE_API_KEY не настроен")
        raise CurrencyAPIError("Сервис обмена валют не настроен")

    url = f"https://v6.exchangerate-api.com/v6/{EXCHANGE_RATE_API_KEY}/latest/{base_currency}"

    try:
        response = requests.get(url, timeout=10)
        logger.info(f"Exchange API request: {response.url}")

        if response.status_code == 200:
            data = response.json()
            if data.get('result') == 'success':
                return data.get('conversion_rates', {})
            else:
                logger.error(f"Exchange API error: {data.get('error-type', 'Unknown error')}")
                raise CurrencyAPIError("Ошибка получения курсов валют")
        else:
            logger.error(f"Exchange API HTTP error: {response.status_code}")
            raise CurrencyAPIError("Ошибка подключения к сервису валют")

    except Exception as e:
        logger.error(f"Exchange API exception: {e}")
        raise CurrencyAPIError(f"Ошибка при получении курсов: {e}")


def convert_currency(amount: float, from_currency: str, to_currency: str) -> Optional[float]:
    """Конвертация суммы из одной валюты в другую.

    Args:
        amount (float): Сумма для конвертации
        from_currency (str): Исходная валюта (3-буквенный код)
        to_currency (str): Целевая валюта (3-буквенный код)

    Returns:
        Optional[float]: Конвертированная сумма или None при ошибке

    Raises:
        CurrencyAPIError: При ошибках конвертации
    """
    if not from_currency or not to_currency:
        return None

    # Если валюты одинаковые
    if from_currency.upper() == to_currency.upper():
        return amount

    try:
        # Проверяем, поддерживаются ли валюты
        currencies = _get_cached_currencies()
        if from_currency.upper() not in currencies:
            raise CurrencyAPIError(f"Исходная валюта не поддерживается: {from_currency}")
        if to_currency.upper() not in currencies:
            raise CurrencyAPIError(f"Целевая валюта не поддерживается: {to_currency}")

        rates = get_exchange_rates("USD")
        if not rates:
            raise CurrencyAPIError("Не удалось получить курсы валют")

        # Получаем курсы относительно USD
        usd_to_from = rates.get(from_currency.upper())
        usd_to_to = rates.get(to_currency.upper())

        if not usd_to_from or not usd_to_to:
            missing = []
            if not usd_to_from:
                missing.append(from_currency)
            if not usd_to_to:
                missing.append(to_currency)
            raise CurrencyAPIError(f"Неизвестные валюты: {', '.join(missing)}")

        # Конвертация: сумма -> USD -> целевая валюта
        amount_in_usd = amount / usd_to_from
        converted_amount = amount_in_usd * usd_to_to

        return round(converted_amount, 4)

    except CurrencyAPIError:
        raise
    except Exception as e:
        logger.error(f"Currency conversion error: {e}")
        raise CurrencyAPIError(f"Ошибка конвертации: {e}")


def get_currency_info(currency_code: str) -> Optional[Dict[str, str]]:
    """Получение информации о валюте.

    Args:
        currency_code (str): Код валюты (3 буквы)

    Returns:
        Optional[Dict[str, str]]: Информация о валюте или None
    """
    if not currency_code or len(currency_code) != 3:
        return None

    try:
        currencies = _get_cached_currencies()
        return currencies.get(currency_code.upper())
    except CurrencyAPIError:
        # Если API недоступен, возвращаем базовую информацию
        logger.warning(f"API недоступен, возвращаю базовую информацию для {currency_code}")
        return {
            'code': currency_code.upper(),
            'name': currency_code.upper(),
            'symbol': _get_currency_symbol(currency_code)
        }


def get_all_supported_currencies() -> List[str]:
    """Получение списка всех поддерживаемых валют.

    Returns:
        List[str]: Список кодов валют
    """
    try:
        currencies = _get_cached_currencies()
        return list(currencies.keys())
    except CurrencyAPIError:
        logger.warning("API недоступен, возвращаю пустой список валют")
        return []


def get_currency_name(currency_code: str) -> str:
    """Получение названия валюты по её коду.

    Args:
        currency_code (str): Код валюты

    Returns:
        str: Название валюты или код если название не найдено
    """
    info = get_currency_info(currency_code)
    if info and 'name' in info:
        return info['name']
    return currency_code.upper()


def refresh_currency_cache() -> bool:
    """Принудительное обновление кэша валют.

    Returns:
        bool: True если обновление успешно, False при ошибке
    """
    global _CURRENCY_CACHE, _CURRENCY_CACHE_TIMESTAMP

    try:
        _CURRENCY_CACHE = _fetch_supported_currencies_from_api()
        _CURRENCY_CACHE_TIMESTAMP = time.time()
        logger.info("Кэш валют принудительно обновлен")
        return True
    except CurrencyAPIError as e:
        logger.error(f"Ошибка обновления кэша: {e}")
        return False
