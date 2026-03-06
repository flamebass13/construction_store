@echo off
REM Construction Store - Startup Script (Windows)

echo ========================================
echo Construction Store - Запуск...
echo ========================================

REM Check if .env exists
if not exist .env (
    echo [!] Файл .env не найден. Создаю из .env.example...
    copy .env.example .env
    echo [i] Пожалуйста, отредактируйте .env файл с вашими настройками
    pause
    exit /b 1
)

REM Check if venv exists
if not exist venv (
    echo [*] Создание виртуального окружения...
    python -m venv venv
)

REM Activate venv
call venv\Scripts\activate.bat

REM Install dependencies
echo [*] Установка зависимостей...
pip install -r requirements.txt -q

REM Run migrations
echo [*] Применение миграций...
alembic upgrade head 2>nul

REM Start server
echo.
echo ========================================
echo   Сервер запущен!
echo   Главная страница: http://localhost:8000
echo   Админ-панель:     http://localhost:8000/admin
echo   Логин: admin@construction.store
echo   Пароль: admin123
echo ========================================
echo.

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
