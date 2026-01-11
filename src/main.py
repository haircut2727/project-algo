"""Главный модуль - точка входа приложения с планировщиком задач."""
import logging
import sys
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

from src.config import Config
from src.modules.facebook_balance import FacebookBalanceMonitor
from src.modules.landing_check import LandingPageChecker
from src.modules.mattermost_notifier import MattermostNotifier

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('notification_service.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


def run_balance_report():
    """Execute balance report only - collects balance data and sends to Mattermost."""
    logger.info("=" * 80)
    logger.info("Starting balance report execution")
    logger.info("=" * 80)
    
    try:
        # Инициализация модулей
        balance_monitor = FacebookBalanceMonitor()
        notifier = MattermostNotifier()
        
        # Проверка балансов Facebook
        logger.info("Checking Facebook balances")
        balance_data = []
        try:
            balance_data = balance_monitor.check_balances()
            logger.info(f"Retrieved balance data for {len(balance_data)} accounts")
        except Exception as e:
            logger.error(f"Error checking balances: {e}", exc_info=True)
            balance_data = []
        
        # Send balance report to Mattermost
        logger.info("Sending balance report to Mattermost")
        try:
            success = notifier.send_balance_only(balance_data=balance_data)
            
            if success:
                logger.info("[OK] Balance report successfully sent to Mattermost")
            else:
                logger.error("[ERROR] Error sending balance report to Mattermost")
        except Exception as e:
            logger.error(f"Critical error sending balance report: {e}", exc_info=True)
        
        logger.info("=" * 80)
        logger.info("Balance report execution completed")
        logger.info("=" * 80)
    
    except Exception as e:
        logger.critical(f"Critical error during balance report execution: {e}", exc_info=True)


def run_daily_report():
    """Execute daily report - collects data and sends to Mattermost."""
    logger.info("=" * 80)
    logger.info("Starting daily report execution")
    logger.info("=" * 80)
    
    try:
        # Инициализация модулей
        balance_monitor = FacebookBalanceMonitor()
        landing_checker = LandingPageChecker()
        notifier = MattermostNotifier()
        
        # 1. Проверка балансов Facebook
        logger.info("Step 1/2: Checking Facebook balances")
        balance_data = []
        try:
            balance_data = balance_monitor.check_balances()
            logger.info(f"Retrieved balance data for {len(balance_data)} accounts")
        except Exception as e:
            logger.error(f"Error checking balances: {e}", exc_info=True)
            balance_data = []
        
        # 2. Landing page health check
        logger.info("Step 2/2: Checking landing pages")
        landing_data = {}
        try:
            landing_data = landing_checker.check_all_landings()
            landing_pages = landing_data.get('landing_pages', [])
            success_count = sum(1 for r in landing_pages if r.get('overall_status') == 'success')
            logger.info(f"Checked {len(landing_pages)} landing pages, {success_count} successful")
        except Exception as e:
            logger.error(f"Error checking landing pages: {e}", exc_info=True)
            landing_data = {'landing_pages': [], 'api_endpoints': {}}
        
        # 3. Send report to Mattermost
        logger.info("Sending report to Mattermost")
        try:
            success = notifier.send_report(
                balance_data=balance_data,
                landing_data=landing_data
            )
            
            if success:
                logger.info("[OK] Report successfully sent to Mattermost")
            else:
                logger.error("[ERROR] Error sending report to Mattermost")
        except Exception as e:
            logger.error(f"Critical error sending report: {e}", exc_info=True)
        
        logger.info("=" * 80)
        logger.info("Daily report execution completed")
        logger.info("=" * 80)
    
    except Exception as e:
        logger.critical(f"Critical error during report execution: {e}", exc_info=True)


def main():
    """Main function - scheduler initialization."""
    logger.info("Starting Notification Service")
    
    # Configuration validation
    try:
        Config.validate()
        logger.info("Configuration is valid")
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    
    # Create scheduler
    moscow_tz = pytz.timezone(Config.TIMEZONE)
    scheduler = BlockingScheduler(timezone=moscow_tz)
    
    # Setup daily run at 9:00 MSK
    scheduler.add_job(
        func=run_daily_report,
        trigger=CronTrigger(
            hour=Config.SCHEDULE_HOUR,
            minute=Config.SCHEDULE_MINUTE,
            timezone=moscow_tz
        ),
        id='daily_report',
        name='Daily monitoring report',
        replace_existing=True
    )
    
    logger.info(f"Scheduler configured: daily run at {Config.SCHEDULE_HOUR:02d}:{Config.SCHEDULE_MINUTE:02d} {Config.TIMEZONE}")
    
    # Auto-run report on startup
    logger.info("Executing initial report...")
    run_daily_report()
    
    try:
        logger.info("Scheduler started. Waiting for scheduled tasks...")
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Stop signal received. Shutting down...")
        scheduler.shutdown()
        logger.info("Scheduler stopped")


if __name__ == '__main__':
    main()
