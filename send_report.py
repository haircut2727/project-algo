# -*- coding: utf-8 -*-
"""Скрипт для отправки статистики по кабинетам и лендингам в Mattermost."""
import sys
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)

if __name__ == '__main__':
    print("="*80)
    print("ОТПРАВКА СТАТИСТИКИ В MATTERMOST")
    print("="*80)
    print()
    
    try:
        from src.main import run_balance_report
        run_balance_report()
        print("\n[OK] Балансы успешно отправлены в Mattermost!")
    except Exception as e:
        print(f"\n[ERROR] Ошибка при отправке балансов: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
