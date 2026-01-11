"""Автоматический запуск Notification Service."""
import sys
import os
import subprocess

def check_python_version():
    """Проверить версию Python."""
    if sys.version_info < (3, 10):
        print("[ERROR] Требуется Python 3.10 или выше")
        return False
    print(f"[OK] Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    return True

def check_dependencies():
    """Проверить установленные зависимости."""
    try:
        import dotenv
        import apscheduler
        import facebook_business
        import requests
        import bs4
        import pytz
        print("[OK] Все зависимости установлены")
        return True
    except ImportError as e:
        print(f"[ERROR] Отсутствует зависимость: {e}")
        print("Запустите: python setup.py")
        return False

def check_env_file():
    """Проверить наличие .env файла."""
    if not os.path.exists(".env"):
        print("[ERROR] Файл .env не найден!")
        print("Создайте .env на основе env.example")
        return False
    print("[OK] Файл .env найден")
    return True

def main():
    """Главная функция запуска."""
    print("=" * 60)
    print("Notification Service - Автоматический запуск")
    print("=" * 60)
    
    # Проверки
    if not check_python_version():
        sys.exit(1)
    
    if not check_dependencies():
        print("\nУстановка зависимостей...")
        try:
            subprocess.check_call([sys.executable, "setup.py"])
        except:
            sys.exit(1)
    
    if not check_env_file():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Запуск сервиса...")
    print("=" * 60 + "\n")
    
    # Запуск основного модуля
    try:
        from src.main import main as service_main
        service_main()
    except KeyboardInterrupt:
        print("\n\nОстановка сервиса...")
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] Ошибка при запуске: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
