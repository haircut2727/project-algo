@echo off
chcp 65001 >nul
echo ========================================
echo Notification Service - Запуск
echo ========================================
echo.

python run.py

if errorlevel 1 (
    echo.
    echo Ошибка при запуске. Проверьте логи выше.
    pause
)
