"""Скрипт установки зависимостей."""
import subprocess
import sys
import os

def install_requirements():
    """Установить зависимости из requirements.txt."""
    print("Установка зависимостей...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("[OK] Зависимости успешно установлены!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Ошибка при установке зависимостей: {e}")
        return False

def check_env_file():
    """Проверить наличие .env файла."""
    if not os.path.exists(".env"):
        print("[WARNING] Файл .env не найден. Создайте его на основе env.example")
        return False
    print("✅ Файл .env найден")
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("Настройка Notification Service")
    print("=" * 60)
    
    if install_requirements():
        check_env_file()
        print("\n[OK] Установка завершена!")
        print("Запустите: python run.py")
    else:
        print("\n[ERROR] Установка не завершена. Проверьте ошибки выше.")
        sys.exit(1)
