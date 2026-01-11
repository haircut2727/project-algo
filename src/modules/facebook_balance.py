"""Модуль мониторинга балансов Facebook рекламных аккаунтов."""
import logging
import time
from typing import List, Dict, Optional
from facebook_business.api import FacebookAdsApi
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.user import User
from src.config import Config
from src.utils.date_utils import get_date_range_days

logger = logging.getLogger(__name__)


class FacebookBalanceMonitor:
    """Класс для мониторинга балансов Facebook рекламных аккаунтов."""
    
    def __init__(self):
        """Инициализация Facebook API."""
        FacebookAdsApi.init(
            access_token=Config.FB_ACCESS_TOKEN,
            app_id=Config.FB_APP_ID,
            app_secret=Config.FB_APP_SECRET
        )
        self.api = FacebookAdsApi.get_default_api()
    
    def get_all_credit_line_accounts(self) -> List[AdAccount]:
        """Получить все рекламные аккаунты с Credit Line."""
        try:
            user = User(fbid='me')
            accounts = user.get_ad_accounts(fields=[
                'id',
                'name',
                'account_id',
                'funding_source',
                'currency',
                'balance',
                'spend_cap',
                'amount_spent'
            ])
            
            credit_line_accounts = []
            for account in accounts:
                # Проверяем, что аккаунт использует Credit Line
                # Credit Line обычно определяется по funding_source или другим полям
                # Здесь упрощенная логика - можно доработать
                try:
                    account_data = account.export_all_data()
                    # Если есть balance и это не prepaid, считаем Credit Line
                    if account_data.get('balance') is not None:
                        credit_line_accounts.append(account)
                except Exception as e:
                    logger.warning(f"Error processing account {account.get_id()}: {e}")
                    continue
            
            return credit_line_accounts
        except Exception as e:
            logger.error(f"Error getting accounts: {e}")
            return []
    
    def get_average_daily_spend(self, account_id: str, days: int = 7) -> Optional[float]:
        """Получить средний дневной расход за последние N дней."""
        try:
            account = AdAccount(account_id)
            start_date, end_date = get_date_range_days(days)
            
            insights = account.get_insights(
                fields=['spend'],
                params={
                    'time_range': {
                        'since': start_date,
                        'until': end_date
                    },
                    'level': 'account'
                }
            )
            
            total_spend = 0.0
            days_count = 0
            
            for insight in insights:
                spend_str = insight.get('spend', '0')
                try:
                    total_spend += float(spend_str)
                    days_count += 1
                except (ValueError, TypeError):
                    continue
            
            if days_count == 0:
                return None
            
            logger.info(f"Account {account_id} - Spend calculation: total_spend=${total_spend:.2f}, days_count={days_count}, requested_days={days}"); return total_spend / days
        except Exception as e:
            logger.error(f"Error getting average daily spend for account {account_id}: {e}")
            return None
    
    def get_current_budget(self, account_id: str) -> Optional[float]:
        """Get current available balance for Credit Line account.
        
        For Credit Line accounts:
        - balance: available credit limit (remaining)
        - amount_spent: already spent amount
        - spend_cap: total spending limit
        
        Returns remaining balance in currency units (not cents).
        """
        try:
            account = AdAccount(account_id)
            account_data = account.api_get(fields=['balance', 'spend_cap', 'amount_spent'])
            
            # Log all raw values for debugging
            balance_raw = account_data.get('balance')
            spend_cap_raw = account_data.get('spend_cap')
            amount_spent_raw = account_data.get('amount_spent')
            
            logger.info(f"Account {account_id} - Raw API values:")
            logger.info(f"  balance (raw): {balance_raw}")
            logger.info(f"  spend_cap (raw): {spend_cap_raw}")
            logger.info(f"  amount_spent (raw): {amount_spent_raw}")
            
            # For Credit Line: remaining = spend_cap - amount_spent (this matches UI)
            spend_cap = spend_cap_raw
            amount_spent = amount_spent_raw
            if spend_cap is not None and amount_spent is not None:
                try:
                    spend_cap_value = float(spend_cap) / 100
                    amount_spent_value = float(amount_spent) / 100
                    remaining = max(0, spend_cap_value - amount_spent_value)
                    logger.info(f"  Calculation: spend_cap - amount_spent = remaining")
                    logger.info(f"  ${spend_cap_value:.2f} - ${amount_spent_value:.2f} = ${remaining:.2f}")
                    return remaining
                except (ValueError, TypeError) as e:
                    logger.warning(f"  Error calculating from spend_cap/amount_spent: {e}")
            
            # Fallback: use balance if available (but this might not be correct for Credit Line)
            if balance_raw is not None:
                try:
                    balance_value = float(balance_raw) / 100
                    logger.warning(f"  Using balance as fallback: ${balance_value:.2f} (may not match UI)")
                    return balance_value
                except (ValueError, TypeError):
                    pass
            
            # Last fallback: just spend_cap if no amount_spent
            if spend_cap is not None:
                try:
                    spend_cap_value = float(spend_cap) / 100
                    logger.warning(f"  Using spend_cap only: ${spend_cap_value:.2f}")
                    return spend_cap_value
                except (ValueError, TypeError):
                    pass
            return None
        except Exception as e:
            logger.error(f"Error getting balance for account {account_id}: {e}")
            return None
    
    def calculate_run_rate(self, account_id: str) -> Optional[Dict]:
        """Рассчитать Run Rate для аккаунта.
        
        Returns:
            Dict с ключами: account_id, current_budget, avg_daily_spend, run_rate_days, status
        """
        current_budget = self.get_current_budget(account_id)
        avg_daily_spend = self.get_average_daily_spend(account_id, days=7)
        
        if current_budget is None or avg_daily_spend is None or avg_daily_spend == 0:
            logger.debug(f"Account {account_id}: Cannot calculate Run Rate - budget={current_budget}, avg_spend={avg_daily_spend}")
            return {
                'account_id': account_id,
                'current_budget': current_budget,
                'avg_daily_spend': avg_daily_spend,
                'run_rate_days': None,
                'status': 'unknown'
            }
        
        run_rate_days = current_budget / avg_daily_spend
        status = 'critical' if run_rate_days < 10 else 'normal'
        
        logger.info(f"Account {account_id} Run Rate calculation:")
        logger.info(f"  Current Budget (remaining): ${current_budget:.2f}")
        logger.info(f"  Average Daily Spend (last 7 days): ${avg_daily_spend:.2f}")
        logger.info(f"  Formula: Run Rate = Current Budget / Avg Daily Spend")
        logger.info(f"  Calculation: ${current_budget:.2f} / ${avg_daily_spend:.2f} = {run_rate_days:.2f} days")
        logger.info(f"  Status: {status}")
        
        return {
            'account_id': account_id,
            'current_budget': current_budget,
            'avg_daily_spend': avg_daily_spend,
            'run_rate_days': round(run_rate_days, 2),
            'status': status
        }
    
    def check_balances(self) -> List[Dict]:
        """Основной метод проверки балансов всех аккаунтов.
        
        Returns:
            Список словарей с информацией о каждом аккаунте
        """
        # Только эти 4 аккаунта для мониторинга
        TARGET_ACCOUNT_IDS = [
            'act_906875361196353',  # 9718//BI Algoritmics Indonesia online
            'act_708396931417755',  # 9718//BI Algoritmics Asia online 2
            'act_4010445422522419',  # 9718//BI Mathematics
            'act_3967613296851651'   # 9718//BI Algonova Indonesia
        ]
        
        logger.info("Starting Facebook account balances check")
        results = []
        
        try:
            accounts = self.get_all_credit_line_accounts()
            logger.info(f"Found {len(accounts)} accounts with Credit Line")
            
            for account in accounts:
                try:
                    account_id = account.get_id()
                    
                    # Фильтруем только нужные аккаунты
                    if account_id not in TARGET_ACCOUNT_IDS:
                        logger.debug(f"Skipping account {account_id} (not in target list)")
                        continue
                    
                    time.sleep(0.5)  # Задержка для избежания rate limit
                    account_name = account.get('name', 'Unknown')
                    
                    run_rate_data = self.calculate_run_rate(account_id)
                    run_rate_data['account_name'] = account_name
                    
                    results.append(run_rate_data)
                    logger.info(f"Account {account_name} ({account_id}): Run Rate = {run_rate_data.get('run_rate_days')} days")
                except Exception as e:
                    logger.error(f"Error processing account {account.get_id()}: {e}")
                    time.sleep(1)  # Увеличенная задержка при ошибке
                    continue
        
        except Exception as e:
            logger.error(f"Critical error checking balances: {e}")
        
        return results
