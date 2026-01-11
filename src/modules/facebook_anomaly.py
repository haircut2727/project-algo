"""Модуль детекции аномалий в метриках Facebook рекламы."""
import logging
import time
from typing import List, Dict, Optional
from facebook_business.api import FacebookAdsApi
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.campaign import Campaign
from facebook_business.adobjects.adset import AdSet
from facebook_business.adobjects.ad import Ad
from src.config import Config
from src.utils.date_utils import get_date_range_days

logger = logging.getLogger(__name__)


class FacebookAnomalyDetector:
    """Класс для детекции аномалий в метриках Facebook рекламы."""
    
    def __init__(self):
        """Инициализация Facebook API."""
        FacebookAdsApi.init(
            access_token=Config.FB_ACCESS_TOKEN,
            app_id=Config.FB_APP_ID,
            app_secret=Config.FB_APP_SECRET
        )
        self.api = FacebookAdsApi.get_default_api()
        self.anomaly_threshold = 1.5  # Порог аномалии: 1.5x от среднего
    
    def get_30day_averages(self, account_id: str) -> Dict[str, float]:
        """Получить средние метрики за последние 30 дней на уровне аккаунта.
        
        Returns:
            Словарь с ключами: cpm, cpc, ctr, cpl
        """
        try:
            account = AdAccount(account_id)
            start_date, end_date = get_date_range_days(30)
            
            insights = account.get_insights(
                fields=['cpm', 'cpc', 'ctr', 'cost_per_lead'],
                params={
                    'time_range': {
                        'since': start_date,
                        'until': end_date
                    },
                    'level': 'account'
                }
            )
            
            totals = {'cpm': 0.0, 'cpc': 0.0, 'ctr': 0.0, 'cpl': 0.0}
            counts = {'cpm': 0, 'cpc': 0, 'ctr': 0, 'cpl': 0}
            
            for insight in insights:
                for metric in ['cpm', 'cpc', 'ctr', 'cost_per_lead']:
                    value_str = insight.get(metric, '0')
                    if value_str and value_str != '0':
                        try:
                            value = float(value_str)
                            if metric == 'cost_per_lead':
                                totals['cpl'] += value
                                counts['cpl'] += 1
                            else:
                                totals[metric] += value
                                counts[metric] += 1
                        except (ValueError, TypeError):
                            continue
            
            averages = {}
            for metric in totals:
                if counts[metric] > 0:
                    averages[metric] = totals[metric] / counts[metric]
                else:
                    averages[metric] = None
            
            return averages
        except Exception as e:
            logger.error(f"Ошибка при получении средних метрик для аккаунта {account_id}: {e}")
            return {'cpm': None, 'cpc': None, 'ctr': None, 'cpl': None}
    
    def get_current_metrics(self, entity_type: str, entity_id: str) -> Dict[str, float]:
        """Получить текущие метрики для сущности (Campaign, AdSet, Ad).
        
        Args:
            entity_type: 'campaign', 'adset' или 'ad'
            entity_id: ID сущности
        
        Returns:
            Словарь с текущими метриками
        """
        try:
            if entity_type == 'campaign':
                entity = Campaign(entity_id)
            elif entity_type == 'adset':
                entity = AdSet(entity_id)
            elif entity_type == 'ad':
                entity = Ad(entity_id)
            else:
                return {}
            
            # Получаем метрики за последние 7 дней (текущий период)
            start_date, end_date = get_date_range_days(7)
            
            insights = entity.get_insights(
                fields=['cpm', 'cpc', 'ctr', 'cost_per_lead'],
                params={
                    'time_range': {
                        'since': start_date,
                        'until': end_date
                    }
                }
            )
            
            if not insights:
                return {}
            
            # Берем последний insight (самые свежие данные)
            latest = insights[0]
            
            metrics = {}
            for metric in ['cpm', 'cpc', 'ctr', 'cost_per_lead']:
                value_str = latest.get(metric, '0')
                if value_str and value_str != '0':
                    try:
                        value = float(value_str)
                        if metric == 'cost_per_lead':
                            metrics['cpl'] = value
                        else:
                            metrics[metric] = value
                    except (ValueError, TypeError):
                        metrics[metric] = None
                else:
                    metrics[metric] = None
            
            return metrics
        except Exception as e:
            logger.error(f"Ошибка при получении метрик для {entity_type} {entity_id}: {e}")
            return {}
    
    def check_anomaly(self, current_value: Optional[float], average_value: Optional[float]) -> bool:
        """Проверить, является ли текущее значение аномалией."""
        if current_value is None or average_value is None or average_value == 0:
            return False
        
        return current_value > (average_value * self.anomaly_threshold)
    
    def detect_anomalies_for_entity(self, account_id: str, entity_type: str, entity_id: str, 
                                   entity_name: str, averages: Dict[str, float]) -> Optional[Dict]:
        """Обнаружить аномалии для конкретной сущности."""
        current_metrics = self.get_current_metrics(entity_type, entity_id)
        
        anomalies = []
        for metric in ['cpm', 'cpc', 'ctr', 'cpl']:
            current = current_metrics.get(metric)
            average = averages.get(metric)
            
            if self.check_anomaly(current, average):
                anomalies.append({
                    'metric': metric.upper(),
                    'current': round(current, 2) if current else None,
                    'average': round(average, 2) if average else None,
                    'ratio': round(current / average, 2) if average and average > 0 else None
                })
        
        if anomalies:
            return {
                'entity_type': entity_type,
                'entity_id': entity_id,
                'entity_name': entity_name,
                'anomalies': anomalies
            }
        
        return None
    
    def get_all_entities(self, account_id: str) -> Dict[str, List[Dict]]:
        """Получить все Campaigns, AdSets и Ads для аккаунта."""
        entities = {
            'campaigns': [],
            'adsets': [],
            'ads': []
        }
        
        try:
            account = AdAccount(account_id)
            
            # Получаем Campaigns
            campaigns = account.get_campaigns(fields=['id', 'name', 'status'])
            for campaign in campaigns:
                if campaign.get('status') == 'ACTIVE':
                    entities['campaigns'].append({
                        'id': campaign.get('id'),
                        'name': campaign.get('name', 'Unknown')
                    })
            
            # Получаем AdSets для каждого Campaign
            for campaign_data in entities['campaigns']:
                try:
                    time.sleep(0.5)  # Задержка для избежания rate limit
                    campaign = Campaign(campaign_data['id'])
                    adsets = campaign.get_ad_sets(fields=['id', 'name', 'status'])
                    for adset in adsets:
                        if adset.get('status') == 'ACTIVE':
                            entities['adsets'].append({
                                'id': adset.get('id'),
                                'name': adset.get('name', 'Unknown'),
                                'campaign_id': campaign_data['id']
                            })
                except Exception as e:
                    logger.warning(f"Ошибка при получении AdSets для Campaign {campaign_data['id']}: {e}")
                    time.sleep(1)  # Увеличенная задержка при ошибке
                    continue
            
            # Получаем Ads для каждого AdSet
            for adset_data in entities['adsets']:
                try:
                    adset = AdSet(adset_data['id'])
                    ads = adset.get_ads(fields=['id', 'name', 'status'])
                    for ad in ads:
                        if ad.get('status') == 'ACTIVE':
                            entities['ads'].append({
                                'id': ad.get('id'),
                                'name': ad.get('name', 'Unknown'),
                                'adset_id': adset_data['id']
                            })
                except Exception as e:
                    logger.warning(f"Ошибка при получении Ads для AdSet {adset_data['id']}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Ошибка при получении сущностей для аккаунта {account_id}: {e}")
        
        return entities
    
    def detect_anomalies(self, account_id: str) -> List[Dict]:
        """Основной метод детекции аномалий для аккаунта.
        
        Returns:
            Список словарей с информацией об аномалиях
        """
        logger.info(f"Начало детекции аномалий для аккаунта {account_id}")
        results = []
        
        try:
            # Получаем средние метрики за 30 дней
            averages = self.get_30day_averages(account_id)
            logger.info(f"Средние метрики за 30 дней: {averages}")
            
            # Получаем все активные сущности
            entities = self.get_all_entities(account_id)
            logger.info(f"Найдено: {len(entities['campaigns'])} campaigns, "
                       f"{len(entities['adsets'])} adsets, {len(entities['ads'])} ads")
            
            # Проверяем Campaigns
            for campaign in entities['campaigns']:
                time.sleep(0.3)  # Задержка между проверками
                anomaly = self.detect_anomalies_for_entity(
                    account_id, 'campaign', campaign['id'], campaign['name'], averages
                )
                if anomaly:
                    results.append(anomaly)
            
            # Проверяем AdSets
            for adset in entities['adsets']:
                time.sleep(0.3)
                anomaly = self.detect_anomalies_for_entity(
                    account_id, 'adset', adset['id'], adset['name'], averages
                )
                if anomaly:
                    results.append(anomaly)
            
            # Проверяем Ads
            for ad in entities['ads']:
                time.sleep(0.3)
                anomaly = self.detect_anomalies_for_entity(
                    account_id, 'ad', ad['id'], ad['name'], averages
                )
                if anomaly:
                    results.append(anomaly)
        
        except Exception as e:
            logger.error(f"Критическая ошибка при детекции аномалий: {e}")
        
        logger.info(f"Обнаружено {len(results)} аномалий")
        return results
