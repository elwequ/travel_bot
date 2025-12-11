import sqlite3
import logging

logger = logging.getLogger(__name__)


def init_db():
    """Инициализация базы данных"""
    conn = sqlite3.connect('travel_bot.db')  # Создаем файл БД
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
    logger.info("Database initialized")


def add_user(user_id, username, first_name, last_name):
    """Добавление пользователя в БД, только если его еще нет"""
    conn = sqlite3.connect('travel_bot.db')
    cursor = conn.cursor()

    # Проверяем, есть ли уже такой пользователь
    cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
    if cursor.fetchone() is None:
        # Пользователя нет - добавляем
        cursor.execute('''
            INSERT INTO users (user_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name))
        conn.commit()

    conn.close()
