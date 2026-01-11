"""Модуль проверки здоровья лендинг-страниц."""
import logging
import requests
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)


class LandingPageChecker:
    """Класс для проверки здоровья лендинг-страниц."""
    
    # Список URL для проверки
    LANDING_URLS = [
        'https://design.algorithmics.id/',
        'https://newautobooking.algorithmics.id/',
        'https://ai.algorithmics.id/',
        'https://test.algonova.id/math/tutors',
        'https://test.algonova.id/math/kids',
        'https://test.algonova.id/math/tutors-green',
        'https://test.algonova.id/math/tutors-blue',
        'https://test.algonova.id/math/tutors-academ',
        'https://test.algonova.id/math/tutors-aubk',
        'https://test.algonova.id/math/tutors-green-aubk',
        'https://test.algonova.id/math/tutors-blue-aubk',
        'https://halo.algorithmics.id/math/tutors-academ',
        'https://halo.algorithmics.id/math/tutors-aubk',
        'https://halo.algorithmics.id/math/tutors-green-aubk',
        'https://halo.algorithmics.id/math/tutors-blue-aubk',
        'https://test.algonova.id/design/art',
        'https://test.algonova.id/design/art-4weeks',
        'https://halo.algorithmics.id/math/tutors',
        'https://halo.algorithmics.id/math/tutors-green',
        'https://halo.algorithmics.id/math/tutors-blue',
    ]
    
    # Селекторы для поиска booking slots (можно расширить)
    BOOKING_SLOT_SELECTORS = [
        '.booking-slot',
        '.booking-slots',
        '[data-booking-slot]',
        '.calendar-slot',
        '.time-slot',
        '.available-slot',
        '.slot-item',
        '#booking-slots',
        '[class*="slot"]',
        '[class*="booking"]',
        '[id*="slot"]',
        '[id*="booking"]',
    ]
    
    def __init__(self, timeout: int = 10):
        """Инициализация checker.
        
        Args:
            timeout: Таймаут для HTTP запросов в секундах
        """
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def check_http_status(self, url: str) -> Dict[str, any]:
        """Проверить HTTP статус страницы.
        
        Returns:
            Словарь с ключами: status_code, success, error
        """
        try:
            response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            return {
                'status_code': response.status_code,
                'success': response.status_code == 200,
                'error': None
            }
        except requests.exceptions.Timeout:
            return {
                'status_code': None,
                'success': False,
                'error': 'Timeout'
            }
        except requests.exceptions.ConnectionError:
            return {
                'status_code': None,
                'success': False,
                'error': 'Connection Error'
            }
        except Exception as e:
            return {
                'status_code': None,
                'success': False,
                'error': str(e)
            }
    
    def check_booking_slots_visible(self, url: str, html_content: str) -> Dict[str, any]:
        """Проверить видимость booking slots на странице.
        
        Args:
            url: URL страницы
            html_content: HTML содержимое страницы
        
        Returns:
            Словарь с ключами: found, selectors_found, error
        """
        try:
            soup = BeautifulSoup(html_content, 'lxml')
            found_selectors = []
            
            for selector in self.BOOKING_SLOT_SELECTORS:
                try:
                    elements = soup.select(selector)
                    if elements:
                        found_selectors.append(selector)
                except Exception:
                    continue
            
            # Дополнительная проверка: ищем ключевые слова в тексте
            text_content = soup.get_text().lower()
            keywords = ['slot', 'booking', 'available', 'time', 'calendar', 'записаться', 'выбрать время']
            keyword_found = any(keyword in text_content for keyword in keywords)
            
            return {
                'found': len(found_selectors) > 0 or keyword_found,
                'selectors_found': found_selectors,
                'keyword_found': keyword_found,
                'error': None
            }
        except Exception as e:
            return {
                'found': False,
                'selectors_found': [],
                'keyword_found': False,
                'error': str(e)
            }
    
    def _check_single_age(self, base_url: str, child_age: int) -> Dict[str, any]:
        """Проверить один endpoint для конкретного возраста.
        
        Args:
            base_url: Базовый URL без параметра childAge
            child_age: Возраст ребенка (6-17)
        
        Returns:
            Словарь с результатами: unique_days, days_with_slots, success, error
        """
        import re
        from collections import defaultdict
        
        # Формируем URL с параметром childAge
        api_url = f"{base_url}&childAge={child_age}"
        
        try:
            response = self.session.get(api_url, timeout=self.timeout)
            
            if response.status_code != 200:
                return {
                    'success': False,
                    'error': f'HTTP {response.status_code}',
                    'unique_days': 0,
                    'days_with_slots': {}
                }
            
            data = response.json()
            
            # Извлекаем items из структуры data.items
            items = []
            if isinstance(data, dict) and 'data' in data:
                if isinstance(data['data'], dict) and 'items' in data['data']:
                    items = data['data']['items']
                elif isinstance(data['data'], list):
                    items = data['data']
            elif isinstance(data, list):
                items = data
            
            # Парсим groupTitle для извлечения дат
            days_slots = defaultdict(int)  # {date: count_of_slots}
            
            for item in items:
                if isinstance(item, dict) and 'groupTitle' in item:
                    group_title = item['groupTitle']
                    # Извлекаем дату из формата "MK DD-MM-YYYY HH:MM"
                    date_match = re.search(r'(\d{2}-\d{2}-\d{4})', group_title)
                    if date_match:
                        date_str = date_match.group(1)
                        days_slots[date_str] += 1
            
            return {
                'success': True,
                'unique_days': len(days_slots),
                'days_with_slots': dict(days_slots),
                'error': None
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'unique_days': 0,
                'days_with_slots': {}
            }
    
    def check_booking_api_endpoints(self) -> Dict[str, any]:
        """Проверить доступность API endpoints для booking.
        
        Проверяет два конкретных API endpoint для всех возрастов от 6 до 17:
        - autobooking API
        - math-tutor API
        
        Логика проверки:
        - Проверяет все возрасты от 6 до 17
        - Находит минимальные значения среди всех возрастов:
          * Минимальное количество уникальных дней (с указанием возраста)
          * Минимальное количество слотов для каждого дня (с указанием возраста)
        - Если минимальное количество дней <= 2 - "Мало слотов, обратите на меня внимание" + возраст
        - Если минимальное количество дней >= 3 - "всё норм"
        - Если в какой-то день минимальное количество слотов < 3 - "Мало слотов, обратите на меня внимание" + возраст
        - Если в какой-то день минимальное количество слотов >= 3 - "Слотов достаточно"
        
        Returns:
            Словарь с результатами проверки обоих endpoints
        """
        api_endpoints_base = {
            'autobooking': 'https://learn.algonova.id/api/v2/online-booking/list?branchCode=Indonesia-autobooking&landingType=autobooking',
            'math_tutor': 'https://learn.algonova.id/api/v2/online-booking/list?branchCode=Indonesia-autobooking&landingType=math-tutor'
        }
        
        results = {}
        ages_to_check = list(range(6, 18))  # От 6 до 17 включительно
        
        for name, base_url in api_endpoints_base.items():
            logger.info(f"Checking {name} for ages {ages_to_check[0]}-{ages_to_check[-1]}")
            
            # Собираем данные для всех возрастов
            all_ages_data = []
            min_unique_days = float('inf')
            all_dates = set()
            
            # Храним данные с информацией о возрасте
            age_data_with_age = []
            min_unique_days = float('inf')
            min_unique_days_age = None
            all_dates = set()
            
            for age in ages_to_check:
                age_result = self._check_single_age(base_url, age)
                if age_result['success']:
                    age_result['age'] = age  # Добавляем возраст в результат
                    age_data_with_age.append(age_result)
                    if age_result['unique_days'] < min_unique_days:
                        min_unique_days = age_result['unique_days']
                        min_unique_days_age = age
                    all_dates.update(age_result['days_with_slots'].keys())
            
            if not age_data_with_age:
                results[name] = {
                    'success': False,
                    'status_code': None,
                    'error': 'All age checks failed'
                }
                continue
            
            # Находим минимальные значения слотов для каждого дня среди всех возрастов
            # и запоминаем возраст, для которого найдено минимальное значение
            min_days_with_slots = {}
            min_slots_age_by_date = {}  # {date: age}
            
            for date in all_dates:
                min_slots = float('inf')
                min_slots_age = None
                for age_data in age_data_with_age:
                    slots = age_data['days_with_slots'].get(date, 0)
                    if slots > 0:  # Учитываем только дни, где есть слоты
                        if slots < min_slots:
                            min_slots = slots
                            min_slots_age = age_data['age']
                
                if min_slots != float('inf'):
                    min_days_with_slots[date] = int(min_slots)
                    min_slots_age_by_date[date] = min_slots_age
            
            # Определяем статус по минимальному количеству дней
            if min_unique_days <= 2:
                days_status = 'Мало слотов, обратите на меня внимание'
                days_status_age = min_unique_days_age
            else:
                days_status = 'всё норм'
                days_status_age = None
            
            # Проверяем слоты по дням (используя минимальные значения)
            slots_status = 'ok'
            slots_details = {}
            for date, slot_count in min_days_with_slots.items():
                age_for_date = min_slots_age_by_date.get(date)
                if slot_count < 3:
                    slots_status = 'Мало слотов, обратите на меня внимание'
                    slots_details[date] = {
                        'count': slot_count,
                        'status': 'Мало слотов, обратите на меня внимание',
                        'age': age_for_date
                    }
                elif slot_count > 3:
                    slots_details[date] = {
                        'count': slot_count,
                        'status': 'збс по слотам',
                        'age': age_for_date
                    }
                else:  # slot_count == 3
                    slots_details[date] = {
                        'count': slot_count,
                        'status': 'ok',
                        'age': age_for_date
                    }
            
            # Если есть хотя бы один день с ошибкой, общий статус - ошибка
            if any(detail['status'] == 'Мало слотов, обратите на меня внимание' for detail in slots_details.values()):
                slots_status = 'Мало слотов, обратите на меня внимание'
            elif any(detail['status'] == 'збс по слотам' for detail in slots_details.values()):
                slots_status = 'збс по слотам'
            
            results[name] = {
                'success': True,
                'status_code': 200,
                'unique_days': int(min_unique_days) if min_unique_days != float('inf') else 0,
                'days_status': days_status,
                'days_status_age': days_status_age,
                'slots_status': slots_status,
                'days_with_slots': min_days_with_slots,
                'slots_details': slots_details,
                'error': None
            }
        
        return results
    
    def check_url(self, url: str) -> Dict[str, any]:
        """Проверить один URL по всем критериям.
        
        Returns:
            Словарь с результатами проверки:
            - url: проверяемый URL
            - http_status: результат проверки HTTP статуса
            - booking_slots: результат проверки booking slots
            - overall_status: 'success', 'warning', 'error'
        """
        logger.info(f"Checking URL: {url}")
        result = {
            'url': url,
            'http_status': {},
            'booking_slots': {},
            'overall_status': 'unknown'
        }
        
        # 1. Проверка HTTP статуса
        http_result = self.check_http_status(url)
        result['http_status'] = http_result
        
        if not http_result['success']:
            result['overall_status'] = 'error'
            return result
        
        # 2. Получаем HTML для проверки booking slots
        try:
            response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            html_content = response.text
            
            # Проверка booking slots
            slots_result = self.check_booking_slots_visible(url, html_content)
            result['booking_slots'] = slots_result
        except Exception as e:
            result['booking_slots'] = {
                'found': False,
                'selectors_found': [],
                'error': str(e)
            }
        
        # Определяем общий статус
        if http_result['success'] and result['booking_slots'].get('found'):
            result['overall_status'] = 'success'
        elif http_result['success']:
            result['overall_status'] = 'warning'
        else:
            result['overall_status'] = 'error'
        
        return result
    
    def check_all_landings(self) -> Dict[str, any]:
        """Проверить все лендинги и API endpoints.
        
        Returns:
            Словарь с результатами проверки:
            - landing_pages: список результатов проверки URL
            - api_endpoints: результаты проверки API endpoints
        """
        logger.info(f"Starting check of {len(self.LANDING_URLS)} landing pages")
        landing_results = []
        
        # Проверка всех URL лендингов
        for url in self.LANDING_URLS:
            try:
                result = self.check_url(url)
                landing_results.append(result)
                logger.info(f"URL {url}: status = {result['overall_status']}")
            except Exception as e:
                logger.error(f"Error checking {url}: {e}")
                landing_results.append({
                    'url': url,
                    'http_status': {'success': False, 'error': str(e)},
                    'booking_slots': {'found': False},
                    'overall_status': 'error'
                })
        
        # Проверка API endpoints
        logger.info("Checking booking API endpoints")
        api_results = self.check_booking_api_endpoints()
        
        success_count = sum(1 for r in landing_results if r['overall_status'] == 'success')
        warning_count = sum(1 for r in landing_results if r['overall_status'] == 'warning')
        error_count = sum(1 for r in landing_results if r['overall_status'] == 'error')
        
        logger.info(f"Landing pages results: {success_count} successful, {warning_count} warnings, {error_count} errors")
        logger.info(f"API endpoints: autobooking={api_results.get('autobooking', {}).get('success')}, math_tutor={api_results.get('math_tutor', {}).get('success')}")
        
        return {
            'landing_pages': landing_results,
            'api_endpoints': api_results
        }
