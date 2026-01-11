"""Конфигурация приложения - загрузка переменных окружения."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Класс для хранения конфигурации из переменных окружения."""
    
    # Facebook API
    FB_ACCESS_TOKEN = os.getenv("FB_ACCESS_TOKEN", "")
    FB_APP_ID = os.getenv("FB_APP_ID", "")
    FB_APP_SECRET = os.getenv("FB_APP_SECRET", "")
    
    # n8n Webhook
    N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "")
    
    # Mattermost (опционально, если нужно напрямую)
    MM_URL = os.getenv("MM_URL", "")
    MM_TOKEN = os.getenv("MM_TOKEN", "")
    MM_CHANNEL_ID = os.getenv("MM_CHANNEL_ID", "")
    
    # n8n Database (опционально)
    N8N_DB_HOST = os.getenv("N8N_DB_HOST", "")
    N8N_DB_NAME = os.getenv("N8N_DB_NAME", "")
    N8N_DB_USER = os.getenv("N8N_DB_USER", "")
    N8N_DB_PASSWORD = os.getenv("N8N_DB_PASSWORD", "")
    N8N_DB_PORT = os.getenv("N8N_DB_PORT", "5432")
    
    # Timezone
    TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")
    SCHEDULE_HOUR = int(os.getenv("SCHEDULE_HOUR", "9"))
    SCHEDULE_MINUTE = int(os.getenv("SCHEDULE_MINUTE", "0"))
    
    @classmethod
    def validate(cls):
        """Проверка обязательных переменных окружения."""
        required = [
            ("FB_ACCESS_TOKEN", cls.FB_ACCESS_TOKEN),
            ("N8N_WEBHOOK_URL", cls.N8N_WEBHOOK_URL),
        ]
        
        missing = [name for name, value in required if not value]
        if missing:
            raise ValueError(f"Отсутствуют обязательные переменные окружения: {', '.join(missing)}")
        
        return True
