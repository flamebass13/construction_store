"""
Pydantic схемы для валидации данных API.
Используются для сериализации/десериализации данных между клиентом и сервером.
"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from datetime import datetime


# ==================== PRODUCT SCHEMAS ====================

class ProductBase(BaseModel):
    """Базовая схема товара"""
    name: str = Field(..., min_length=1, max_length=200, description="Название товара")
    description: Optional[str] = Field(None, max_length=1000, description="Описание товара")
    price: float = Field(..., ge=0, description="Цена товара")
    image_url: Optional[str] = Field(None, max_length=500, description="URL изображения")
    is_active: bool = Field(True, description="Активность товара")


class ProductCreate(ProductBase):
    """Схема для создания товара"""
    pass


class ProductUpdate(BaseModel):
    """Схема для обновления товара (все поля опциональны)"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    price: Optional[float] = Field(None, ge=0)
    image_url: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class ProductResponse(ProductBase):
    """Схема ответа с товаром"""
    id: int

    class Config:
        from_attributes = True


# ==================== LEAD SCHEMAS ====================

class LeadBase(BaseModel):
    """Базовая схема заявки"""
    name: str = Field(..., min_length=2, max_length=100, description="Имя клиента")
    phone: str = Field(..., min_length=10, max_length=20, description="Номер телефона")


class LeadCreate(LeadBase):
    """Схема для создания заявки с сайта"""
    product_id: Optional[int] = Field(None, description="ID товара")


class LeadUpdate(BaseModel):
    """Схема для обновления статуса заявки"""
    status: str = Field(..., description="Новый статус заявки")


class LeadResponse(LeadBase):
    """Схема ответа с заявкой"""
    id: int
    product_id: Optional[int] = None
    created_at: datetime
    status: str
    product: Optional[ProductResponse] = None

    class Config:
        from_attributes = True


# ==================== USER SCHEMAS ====================

class UserBase(BaseModel):
    """Базовая схема пользователя"""
    email: EmailStr = Field(..., description="Email пользователя")


class UserCreate(UserBase):
    """Схема для создания пользователя"""
    password: str = Field(..., min_length=6, max_length=100, description="Пароль")


class UserLogin(BaseModel):
    """Схема для авторизации"""
    email: EmailStr = Field(..., description="Email")
    password: str = Field(..., description="Пароль")


class UserResponse(UserBase):
    """Схема ответа с пользователем"""
    id: int

    class Config:
        from_attributes = True


# ==================== AUTH SCHEMAS ====================

class Token(BaseModel):
    """Схема JWT токена"""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Данные, извлекаемые из токена"""
    email: Optional[str] = None


# ==================== COMMON SCHEMAS ====================

class MessageResponse(BaseModel):
    """Стандартный ответ с сообщением"""
    message: str
    success: bool = True


class PaginatedResponse(BaseModel):
    """Пагинированный ответ"""
    items: list
    total: int
    page: int
    pages: int
