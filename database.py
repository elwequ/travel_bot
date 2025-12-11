import sqlite3
import logging

logger = logging.getLogger(__name__)


class DatabaseHandler:
    """Класс для работы с базой данных бота"""

    def __init__(self, db_path='travel_bot.db'):
        """
        Инициализация обработчика базы данных

        Args:
            db_path (str): Путь к файлу базы данных
        """
        self.db_path = db_path
        self.init_db()

    def _get_connection(self):
        """Получение соединения с базой данных"""
        return sqlite3.connect(self.db_path)

    def init_db(self):
        """Инициализация структуры базы данных"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица для посещенных стран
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

    def add_user(self, user_id, username, first_name, last_name):
        """
        Добавление пользователя в БД, только если его еще нет

        Args:
            user_id (int): Telegram ID пользователя
            username (str): Имя пользователя Telegram
            first_name (str): Имя пользователя
            last_name (str): Фамилия пользователя

        Returns:
            bool: True если пользователь добавлен, False если уже существует
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Проверяем, есть ли уже такой пользователь
            cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
            if cursor.fetchone() is None:
                # Пользователя нет - добавляем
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

    def get_user(self, user_id):
        """
        Получение информации о пользователе

        Args:
            user_id (int): Telegram ID пользователя

        Returns:
            dict: Информация о пользователе или None если не найден
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT user_id, username, first_name, last_name, created_at 
                FROM users WHERE user_id = ?
            ''', (user_id,))
            user_data = cursor.fetchone()

            if user_data:
                return {
                    'user_id': user_data[0],
                    'username': user_data[1],
                    'first_name': user_data[2],
                    'last_name': user_data[3],
                    'created_at': user_data[4]
                }
            return None
        finally:
            conn.close()

    def add_visited_country(self, user_id, country_code, country_name):
        """
        Добавление посещенной страны для пользователя

        Args:
            user_id (int): Telegram ID пользователя
            country_code (str): Код страны
            country_name (str): Название страны

        Returns:
            bool: True если страна добавлена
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

    def get_visited_countries(self, user_id):
        """
        Получение списка посещенных стран пользователя

        Args:
            user_id (int): Telegram ID пользователя

        Returns:
            list: Список стран пользователя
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


# Функции для обратной совместимости со старым кодом
def init_db():
    """Функция для обратной совместимости"""
    return db_handler.init_db()


def add_user(user_id, username, first_name, last_name):
    """Функция для обратной совместимости"""
    return db_handler.add_user(user_id, username, first_name, last_name)
