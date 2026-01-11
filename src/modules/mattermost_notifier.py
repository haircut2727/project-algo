"""Модуль отправки уведомлений на n8n webhook."""
import logging
import requests
from typing import List, Dict
from src.config import Config
from src.utils.date_utils import now_moscow

logger = logging.getLogger(__name__)


class MattermostNotifier:
    """Класс для отправки уведомлений на n8n webhook."""
    
    def __init__(self):
        """Инициализация n8n webhook клиента."""
        self.webhook_url = Config.N8N_WEBHOOK_URL
        self.headers = {
            'Content-Type': 'application/json'
        }
    
    def format_report(self, balance_data: List[Dict], landing_data: Dict) -> Dict:
        """Format full report for sending to n8n webhook.
        
        Returns:
            Dictionary with report data in JSON format
        """
        current_time = now_moscow().strftime("%Y-%m-%d %H:%M:%S MSK")
        
        # Формируем текстовое сообщение для Mattermost
        message_lines = []
        
        # Добавляем информацию по каждому аккаунту Facebook
        for acc in balance_data:
            account_name = acc.get('account_name', 'Unknown')
            current_budget = acc.get('current_budget')
            run_rate_days = acc.get('run_rate_days')
            
            message_lines.append(f"**{account_name}**")
            
            if current_budget is not None:
                message_lines.append(f"Текущий остаток - ${current_budget:,.2f}")
            else:
                message_lines.append("Текущий остаток - N/A")
            
            if run_rate_days is not None:
                # Определяем эмодзи в зависимости от количества дней
                if run_rate_days < 10:
                    emoji = "🆘"
                elif run_rate_days <= 14.99:
                    emoji = "⚠️"
                else:  # >= 15
                    emoji = "✅"
                
                # Правильное склонение слова "дня"
                days_int = int(run_rate_days)
                if days_int == 1:
                    days_word = "день"
                elif 2 <= days_int <= 4:
                    days_word = "дня"
                else:
                    days_word = "дней"
                
                message_lines.append(f"Осталось бюджета на {run_rate_days:.2f} {days_word} {emoji}")
            else:
                message_lines.append("Осталось бюджета на N/A")
            
            message_lines.append("")  # Пустая строка между аккаунтами
        
        # Добавляем информацию о Landing Health Check
        api_endpoints = landing_data.get('api_endpoints', {})
        
        if api_endpoints:
            # Добавляем разделитель только если есть данные о балансах
            if balance_data:
                message_lines.append("")  # Разделитель
                message_lines.append("---")
                message_lines.append("")
            
            endpoint_names = {
                'autobooking': 'Autobooking API',
                'math_tutor': 'Math Tutor API'
            }
            
            for endpoint_key, endpoint_name in endpoint_names.items():
                endpoint_data = api_endpoints.get(endpoint_key, {})
                
                if not endpoint_data.get('success'):
                    message_lines.append(f"**{endpoint_name}:**")
                    message_lines.append(f"[ERROR] {endpoint_data.get('error', 'Unknown error')}")
                    message_lines.append("")
                    continue
                
                unique_days = endpoint_data.get('unique_days', 0)
                slots_details = endpoint_data.get('slots_details', {})
                
                message_lines.append(f"**{endpoint_name}:**")
                
                # Эмодзи для количества дней
                days_emoji = "✅" if unique_days >= 3 else "‼️"
                message_lines.append(f"Количество уникальных дней: {unique_days} {days_emoji}")
                
                # Детали по дням
                if slots_details:
                    message_lines.append("По Дням:")
                    for date, detail in sorted(slots_details.items()):
                        count = detail.get('count', 0)
                        status = detail.get('status', 'unknown')
                        age = detail.get('age')
                        
                        if status == 'Мало слотов, обратите на меня внимание':
                            age_text = f"на возрасте {age}" if age else ""
                            message_lines.append(f"{date}: {count} слотов — Мало слотов, {age_text} ⚠️")
                        elif status == 'збс по слотам':
                            message_lines.append(f"{date}: {count} слотов — Слотов достаточно ✅")
                        else:  # ok (3 слота) или другой статус
                            message_lines.append(f"{date}: {count} слотов — Слотов достаточно ✅")
                
                message_lines.append("")  # Пустая строка между endpoints
        
        message_text = "\n".join(message_lines).strip()
        
        # Формируем JSON для n8n webhook
        report = {
            'timestamp': current_time,
            'message': message_text,
            'report_type': 'daily_monitoring',
            'facebook_balances': {
                'accounts': balance_data
            },
            'landing_pages': landing_data
        }
        
        return report
    
    def send_notification(self, report_data: Dict) -> bool:
        """Отправить отчет на n8n webhook.
        
        Args:
            report_data: Данные отчета в формате JSON
        
        Returns:
            True если успешно отправлено, False иначе
        """
        try:
            response = requests.post(
                self.webhook_url,
                json=report_data,
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code in [200, 201, 204]:
                logger.info("Report successfully sent to n8n webhook")
                return True
            else:
                logger.error(f"Error sending to n8n webhook: {response.status_code} - {response.text}")
                return False
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error sending to n8n webhook: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending to n8n webhook: {e}")
            return False
    
    def format_balance_only(self, balance_data: List[Dict]) -> Dict:
        """Format balance report only (without landing pages).
        
        Returns:
            Dictionary with report data in JSON format
        """
        current_time = now_moscow().strftime("%Y-%m-%d %H:%M:%S MSK")
        
        # Формируем текстовое сообщение для Mattermost
        message_lines = []
        
        # Добавляем информацию по каждому аккаунту Facebook
        for acc in balance_data:
            account_name = acc.get('account_name', 'Unknown')
            current_budget = acc.get('current_budget')
            run_rate_days = acc.get('run_rate_days')
            
            message_lines.append(f"**{account_name}**")
            
            if current_budget is not None:
                message_lines.append(f"Текущий остаток - ${current_budget:,.2f}")
            else:
                message_lines.append("Текущий остаток - N/A")
            
            if run_rate_days is not None:
                # Определяем эмодзи в зависимости от количества дней
                if run_rate_days < 10:
                    emoji = "🆘"
                elif run_rate_days <= 14.99:
                    emoji = "⚠️"
                else:  # >= 15
                    emoji = "✅"
                
                # Правильное склонение слова "дня"
                days_int = int(run_rate_days)
                if days_int == 1:
                    days_word = "день"
                elif 2 <= days_int <= 4:
                    days_word = "дня"
                else:
                    days_word = "дней"
                
                message_lines.append(f"Осталось бюджета на {run_rate_days:.2f} {days_word} {emoji}")
            else:
                message_lines.append("Осталось бюджета на N/A")
            
            message_lines.append("")  # Пустая строка между аккаунтами
        
        message_text = "\n".join(message_lines).strip()
        
        # Формируем JSON для n8n webhook
        report = {
            'timestamp': current_time,
            'message': message_text,
            'report_type': 'balance_only',
            'facebook_balances': {
                'accounts': balance_data
            }
        }
        
        return report
    
    def send_report(self, balance_data: List[Dict], landing_data: Dict) -> bool:
        """Send full report to n8n webhook.
        
        Args:
            balance_data: Facebook balance data
            landing_data: Landing pages check results (dict with landing_pages and api_endpoints)
        
        Returns:
            True if successfully sent
        """
        report = self.format_report(balance_data, landing_data)
        return self.send_notification(report)
    
    def send_balance_only(self, balance_data: List[Dict]) -> bool:
        """Send balance report only (without landing pages).
        
        Args:
            balance_data: Facebook balance data
        
        Returns:
            True if successfully sent
        """
        report = self.format_balance_only(balance_data)
        return self.send_notification(report)
