"""Утилиты для работы с датами и таймзонами."""
from datetime import datetime, timedelta
import pytz


def get_moscow_timezone():
    """Возвращает таймзону Europe/Moscow."""
    return pytz.timezone("Europe/Moscow")


def now_moscow():
    """Возвращает текущее время в таймзоне Moscow."""
    return datetime.now(get_moscow_timezone())


def get_date_range_days(days_back: int):
    """Возвращает кортеж (start_date, end_date) для последних N дней в формате для Facebook API."""
    moscow_tz = get_moscow_timezone()
    end_date = datetime.now(moscow_tz)
    start_date = end_date - timedelta(days=days_back)
    
    # Facebook API ожидает формат YYYY-MM-DD
    return (
        start_date.strftime("%Y-%m-%d"),
        end_date.strftime("%Y-%m-%d")
    )


def get_last_24h_range():
    """Возвращает диапазон дат для последних 24 часов."""
    moscow_tz = get_moscow_timezone()
    end_date = datetime.now(moscow_tz)
    start_date = end_date - timedelta(hours=24)
    
    return (
        start_date.strftime("%Y-%m-%d %H:%M:%S"),
        end_date.strftime("%Y-%m-%d %H:%M:%S")
    )
