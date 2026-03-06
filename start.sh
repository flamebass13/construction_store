#!/bin/bash
# Construction Store - Startup Script (Linux/macOS)

echo "🏗️  Construction Store - Запуск..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  Файл .env не найден. Создаю из .env.example..."
    cp .env.example .env
    echo "📝 Пожалуйста, отредактируйте .env файл с вашими настройками"
    exit 1
fi

# Check if venv exists
if [ ! -d venv ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "📥 Установка зависимостей..."
pip install -r requirements.txt -q

# Run migrations
echo "🔄 Применение миграций..."
alembic upgrade head 2>/dev/null || echo "⚠️  Миграции уже применены или БД не настроена"

# Start server
echo "🚀 Запуск сервера..."
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🌐 Главная страница: http://localhost:8000"
echo "  🔐 Админ-панель:     http://localhost:8000/admin"
echo "  👤 Логин: admin@construction.store"
echo "  🔑 Пароль: admin123"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
