"""
Конфигурация приложения.
Загружает настройки из переменных окружения и .env файла.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Настройки приложения"""
    
    # Настройки приложения
    APP_NAME: str = "Construction Store"
    SECRET_KEY: str = "super_secret_key_change_me_in_production_12345"
    DEBUG: bool = False
    
    # Настройки БД
    DATABASE_URL: str = "postgresql+asyncpg://postgres:5555@localhost/construction_db"
    
    # Настройки почты
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "your_email@gmail.com"
    SMTP_PASSWORD: str = "your_app_password"
    MANAGER_EMAIL: str = "manager@example.com"
    
    # Настройки администратора (для первого запуска)
    ADMIN_EMAIL: str = "admin@construction.store"
    ADMIN_PASSWORD: str = "admin123"
    
    # Настройки JWT (добавляются динамически)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 часа
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # Игнорировать лишние переменные в .env


# Создаем экземпляр настроек
settings = Settings()
