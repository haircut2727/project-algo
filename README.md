# Python Notification Service

Сервис для ежедневного мониторинга Facebook рекламы, n8n статистики и проверки лендингов с отправкой консолидированного отчета в Mattermost через n8n webhook.

## Быстрый старт

### 1. Установка зависимостей

```bash
python setup.py
```

Или вручную:
```bash
pip install -r requirements.txt
```

### 2. Настройка

Файл `.env` уже создан с данными Meta. При необходимости отредактируйте его.

### 3. Запуск

**Windows:**
```bash
start.bat
```

**Linux/Mac:**
```bash
python run.py
```

Или напрямую:
```bash
python src/main.py
```

## Функциональность

1. **Facebook Balance Monitor** - мониторинг балансов рекламных аккаунтов с расчетом Run Rate
2. **Facebook Anomaly Detection** - детекция аномалий в метриках (CPM, CPC, CTR, CPL)
3. **n8n CAPI Statistics** - сбор статистики событий за последние 24 часа
4. **Landing Page Health Check** - проверка доступности и работоспособности лендингов
5. **Mattermost Notifications** - отправка отчетов через n8n webhook

## Автоматический запуск

Сервис автоматически:
- Выполняет отчет при старте
- Запускает ежедневный отчет в 9:00 МСК
- Работает в фоновом режиме

## Структура проекта

```
project-algo/
├── src/
│   ├── main.py                 # Точка входа, scheduler
│   ├── config.py               # Загрузка конфигурации
│   ├── modules/
│   │   ├── facebook_balance.py
│   │   ├── facebook_anomaly.py
│   │   ├── n8n_stats.py
│   │   ├── landing_check.py
│   │   └── mattermost_notifier.py
│   └── utils/
│       └── date_utils.py
├── .env                        # Конфигурация (не в git)
├── requirements.txt
├── setup.py                    # Установка зависимостей
├── run.py                      # Автоматический запуск
└── start.bat                   # Запуск для Windows
```

## Логи

Логи сохраняются в файл `notification_service.log` и выводятся в консоль.

## Остановка

Нажмите `Ctrl+C` для остановки сервиса.

## Требования

- Python 3.11+
- Facebook Marketing API credentials
- n8n webhook URL

## Лицензия

MIT
