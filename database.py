"""
Модуль работы с базой данных.
Управление SQLite базой данных для хранения пользователей и их данных.
"""

import sqlite3
import logging
from typing import Optional, Dict, List, Any

logger = logging.getLogger(__name__)


class DatabaseHandler:
    """Класс для работы с базой данных бота."""

    def __init__(self, db_path: str = 'travel_bot.db') -> None:
        """
        Инициализация обработчика базы данных.

        Args:
            db_path (str): Путь к файлу базы данных

        Raises:
            sqlite3.Error: При ошибках подключения к БД
        """
        self.db_path = db_path
        self.init_db()
        self._migrate_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Получение соединения с базой данных.

        Returns:
            sqlite3.Connection: Соединение с базой данных
        """
        return sqlite3.connect(self.db_path)

    def init_db(self) -> None:
        """Инициализация структуры базы данных.

        Raises:
            sqlite3.Error: При ошибках выполнения SQL-запросов
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS visited_countries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                country_code TEXT,
                country_name TEXT,
                visited_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')

        conn.commit()
        conn.close()
        logger.info("База данных инициализирована")

    def _migrate_db(self) -> None:
        """Миграция базы данных - добавление недостающих столбцов.

        Raises:
            sqlite3.Error: При ошибках выполнения SQL-запросов
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Проверяем существование столбца country_code в таблице users
            cursor.execute("PRAGMA table_info(users)")
            columns = [column[1] for column in cursor.fetchall()]

            if 'country_code' not in columns:
                cursor.execute('ALTER TABLE users ADD COLUMN country_code TEXT')
                logger.info("Добавлен столбец country_code в таблицу users")
                conn.commit()
        except Exception as e:
            logger.error(f"Ошибка миграции базы данных: {e}")
        finally:
            conn.close()

    def add_user(self, user_id: int, username: Optional[str],
                 first_name: Optional[str], last_name: Optional[str]) -> bool:
        """
        Добавление пользователя в БД, только если его еще нет.

        Args:
            user_id (int): Telegram ID пользователя
            username (Optional[str]): Имя пользователя Telegram
            first_name (Optional[str]): Имя пользователя
            last_name (Optional[str]): Фамилия пользователя

        Returns:
            bool: True если пользователь добавлен, False если уже существует

        Raises:
            sqlite3.Error: При ошибках выполнения SQL-запросов
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
            if cursor.fetchone() is None:
                cursor.execute('''
                    INSERT INTO users (user_id, username, first_name, last_name)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, username, first_name, last_name))
                conn.commit()
                logger.info(f"Пользователь {user_id} добавлен в БД")
                return True
            else:
                logger.info(f"Пользователь {user_id} уже существует в БД")
                return False
        finally:
            conn.close()

    def update_user_country(self, user_id: int, country_code: Optional[str]) -> bool:
        """
        Обновление кода страны пользователя. Создает запись пользователя, если он не существует.

        Args:
            user_id (int): Telegram ID пользователя
            country_code (Optional[str]): Код страны (например, 'RU', 'US')

        Returns:
            bool: True если обновление успешно

        Raises:
            sqlite3.Error: При ошибках выполнения SQL-запросов
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Попытка обновить страну существующего пользователя
            cursor.execute('''
                UPDATE users 
                SET country_code = ?
                WHERE user_id = ?
            ''', (country_code, user_id))

            # Если пользователь не был обновлен (его не существовало), создаем новую запись
            if cursor.rowcount == 0:
                logger.warning(f"Пользователь {user_id} не найден. Создание новой записи.")
                # Здесь мы не знаем username, first_name, last_name, поэтому оставляем их NULL
                cursor.execute('''
                    INSERT OR IGNORE INTO users (user_id, country_code)
                    VALUES (?, ?)
                ''', (user_id, country_code))

            conn.commit()
            logger.info(f"Страна пользователя {user_id} установлена/обновлена: {country_code}")
            return True

        except Exception as e:
            logger.error(f"Ошибка при обновлении страны пользователя {user_id}: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()

    def get_user_country(self, user_id: int) -> Optional[str]:
        """
        Получение кода страны пользователя.

        Args:
            user_id (int): Telegram ID пользователя

        Returns:
            Optional[str]: Код страны или None если не установлен

        Raises:
            sqlite3.Error: При ошибках выполнения SQL-запросов
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('SELECT country_code FROM users WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            return result[0] if result and result[0] else None
        except sqlite3.OperationalError as e:
            # Если столбца нет - возвращаем None
            if "no such column" in str(e):
                logger.warning(f"Столбец country_code не найден: {e}")
                return None
            raise
        finally:
            conn.close()

    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """
        Получение информации о пользователе.

        Args:
            user_id (int): Telegram ID пользователя

        Returns:
            Optional[Dict[str, Any]]: Информация о пользователе или None если не найден

        Raises:
            sqlite3.Error: При ошибках выполнения SQL-запросов
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT user_id, username, first_name, last_name, country_code, created_at 
                FROM users WHERE user_id = ?
            ''', (user_id,))
            user_data = cursor.fetchone()

            if user_data:
                return {
                    'user_id': user_data[0],
                    'username': user_data[1],
                    'first_name': user_data[2],
                    'last_name': user_data[3],
                    'country_code': user_data[4],
                    'created_at': user_data[5]
                }
            return None
        finally:
            conn.close()

    def add_visited_country(self, user_id: int, country_code: str,
                           country_name: str) -> bool:
        """
        Добавление посещенной страны для пользователя.

        Args:
            user_id (int): Telegram ID пользователя
            country_code (str): Код страны
            country_name (str): Название страны

        Returns:
            bool: True если страна добавлена

        Raises:
            sqlite3.Error: При ошибках выполнения SQL-запросов
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT INTO visited_countries (user_id, country_code, country_name)
                VALUES (?, ?, ?)
            ''', (user_id, country_code, country_name))
            conn.commit()
            logger.info(f"Добавлена страна {country_name} для пользователя {user_id}")
            return True
        finally:
            conn.close()

    def get_visited_countries(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Получение списка посещенных стран пользователя.

        Args:
            user_id (int): Telegram ID пользователя

        Returns:
            List[Dict[str, Any]]: Список стран пользователя

        Raises:
            sqlite3.Error: При ошибках выполнения SQL-запросов
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT country_code, country_name, visited_date
                FROM visited_countries 
                WHERE user_id = ?
                ORDER BY visited_date DESC
            ''', (user_id,))
            countries = cursor.fetchall()

            return [
                {
                    'country_code': country[0],
                    'country_name': country[1],
                    'visited_date': country[2]
                }
                for country in countries
            ]
        finally:
            conn.close()


# Создаем глобальный экземпляр для обратной совместимости
db_handler = DatabaseHandler()


def init_db() -> None:
    """Инициализация базы данных (функция для обратной совместимости).

    Raises:
        sqlite3.Error: При ошибках выполнения SQL-запросов
    """
    db_handler.init_db()


def add_user(user_id: int, username: Optional[str],
             first_name: Optional[str], last_name: Optional[str]) -> bool:
    """Добавление пользователя в БД (функция для обратной совместимости).

    Args:
        user_id (int): Telegram ID пользователя
        username (Optional[str]): Имя пользователя Telegram
        first_name (Optional[str]): Имя пользователя
        last_name (Optional[str]): Фамилия пользователя

    Returns:
        bool: True если пользователь добавлен, False если уже существует

    Raises:
        sqlite3.Error: При ошибках выполнения SQL-запросов
    """
    return db_handler.add_user(user_id, username, first_name, last_name)
