"""Модуль сбора статистики n8n CAPI."""
import logging
from typing import Dict, Optional
from abc import ABC, abstractmethod
from src.config import Config
from src.utils.date_utils import get_last_24h_range

logger = logging.getLogger(__name__)


class N8nStatsInterface(ABC):
    """Абстрактный интерфейс для получения статистики n8n."""
    
    @abstractmethod
    def fetch_stats(self, start_time: str, end_time: str) -> Dict:
        """Получить статистику за указанный период.
        
        Args:
            start_time: Начало периода (формат зависит от реализации)
            end_time: Конец периода
        
        Returns:
            Словарь с ключами: total_events, sent_to_fb, sent_to_google, 
            acknowledged_fb, acknowledged_google
        """
        pass


class N8nPostgresCollector(N8nStatsInterface):
    """Реализация через PostgreSQL (заглушка для будущей реализации)."""
    
    def __init__(self):
        """Инициализация подключения к БД."""
        self.db_host = Config.N8N_DB_HOST
        self.db_name = Config.N8N_DB_NAME
        self.db_user = Config.N8N_DB_USER
        self.db_password = Config.N8N_DB_PASSWORD
        self.db_port = Config.N8N_DB_PORT
    
    def fetch_stats(self, start_time: str, end_time: str) -> Dict:
        """Получить статистику из PostgreSQL.
        
        TODO: Реализовать SQL запросы к таблицам n8n:
        - Таблица executions или workflow_statistics
        - Фильтрация по времени и типу workflow (CAPI для FB/Google)
        - Подсчет событий по статусам
        
        Пример SQL (псевдокод):
        SELECT 
            COUNT(*) as total_events,
            SUM(CASE WHEN destination = 'facebook' THEN 1 ELSE 0 END) as sent_to_fb,
            SUM(CASE WHEN destination = 'google' THEN 1 ELSE 0 END) as sent_to_google,
            SUM(CASE WHEN destination = 'facebook' AND status = 'acknowledged' THEN 1 ELSE 0 END) as acknowledged_fb,
            SUM(CASE WHEN destination = 'google' AND status = 'acknowledged' THEN 1 ELSE 0 END) as acknowledged_google
        FROM n8n_executions
        WHERE created_at BETWEEN start_time AND end_time
        AND workflow_type = 'capi'
        """
        # Заглушка - возвращаем mock данные
        logger.warning("N8nPostgresCollector: Используются mock данные. Реализуйте подключение к БД.")
        return self._get_mock_data()
    
    def _get_mock_data(self) -> Dict:
        """Возвращает mock данные для разработки."""
        return {
            'total_events': 1250,
            'sent_to_fb': 850,
            'sent_to_google': 400,
            'acknowledged_fb': 820,
            'acknowledged_google': 390,
            'failed_fb': 30,
            'failed_google': 10
        }


class N8nAPICollector(N8nStatsInterface):
    """Реализация через REST API n8n (заглушка для будущей реализации)."""
    
    def __init__(self, api_url: str, api_key: str):
        """Инициализация API клиента."""
        self.api_url = api_url
        self.api_key = api_key
    
    def fetch_stats(self, start_time: str, end_time: str) -> Dict:
        """Получить статистику через REST API.
        
        TODO: Реализовать HTTP запросы к n8n API:
        - GET /api/v1/executions?startDate=...&endDate=...
        - Фильтрация по workflow ID для CAPI
        - Агрегация результатов
        
        Пример запроса:
        import requests
        headers = {'X-N8N-API-KEY': self.api_key}
        response = requests.get(
            f'{self.api_url}/api/v1/executions',
            params={'startDate': start_time, 'endDate': end_time},
            headers=headers
        )
        """
        # Заглушка - возвращаем mock данные
        logger.warning("N8nAPICollector: Используются mock данные. Реализуйте API запросы.")
        return {
            'total_events': 1100,
            'sent_to_fb': 750,
            'sent_to_google': 350,
            'acknowledged_fb': 730,
            'acknowledged_google': 340,
            'failed_fb': 20,
            'failed_google': 10
        }


class N8nStatsCollector:
    """Основной класс для сбора статистики n8n CAPI."""
    
    def __init__(self, collector: Optional[N8nStatsInterface] = None):
        """Инициализация коллектора.
        
        Args:
            collector: Реализация интерфейса. Если None, используется mock.
        """
        if collector is None:
            # По умолчанию используем mock
            self.collector = N8nPostgresCollector()
        else:
            self.collector = collector
    
    def fetch_last_24h_stats(self) -> Dict:
        """Получить статистику за последние 24 часа.
        
        Returns:
            Словарь со статистикой:
            - total_events: общее количество событий
            - sent_to_fb: отправлено в Facebook
            - sent_to_google: отправлено в Google
            - acknowledged_fb: подтверждено Facebook
            - acknowledged_google: подтверждено Google
            - failed_fb: ошибки Facebook
            - failed_google: ошибки Google
            - success_rate_fb: процент успеха для FB
            - success_rate_google: процент успеха для Google
        """
        try:
            start_time, end_time = get_last_24h_range()
            logger.info(f"Получение статистики n8n за период: {start_time} - {end_time}")
            
            raw_stats = self.collector.fetch_stats(start_time, end_time)
            
            # Вычисляем проценты успеха
            stats = raw_stats.copy()
            
            if stats.get('sent_to_fb', 0) > 0:
                stats['success_rate_fb'] = round(
                    (stats.get('acknowledged_fb', 0) / stats['sent_to_fb']) * 100, 2
                )
            else:
                stats['success_rate_fb'] = 0.0
            
            if stats.get('sent_to_google', 0) > 0:
                stats['success_rate_google'] = round(
                    (stats.get('acknowledged_google', 0) / stats['sent_to_google']) * 100, 2
                )
            else:
                stats['success_rate_google'] = 0.0
            
            logger.info(f"Статистика n8n: {stats}")
            return stats
        
        except Exception as e:
            logger.error(f"Ошибка при получении статистики n8n: {e}")
            return {
                'total_events': 0,
                'sent_to_fb': 0,
                'sent_to_google': 0,
                'acknowledged_fb': 0,
                'acknowledged_google': 0,
                'failed_fb': 0,
                'failed_google': 0,
                'success_rate_fb': 0.0,
                'success_rate_google': 0.0,
                'error': str(e)
            }
