"""
API эндпоинты для магазина стройматериалов.
Включает: публичное API (товары, заявки) и защищенное API (админ-панель).
"""
from fastapi import APIRouter, Depends, HTTPException, status, Form, Request, UploadFile, File
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update, delete
from sqlalchemy.orm import selectinload
from typing import Optional, List
import os
import shutil
from datetime import timedelta

from app.core.database import get_db
from app.core.config import settings
from app.models.models import Product, Lead, User
from app.schemas.schemas import (
    ProductCreate, ProductUpdate, ProductResponse,
    LeadCreate, LeadUpdate, LeadResponse,
    UserCreate, UserResponse, Token, MessageResponse
)
from app.utils.auth import (
    verify_password, get_password_hash, create_access_token,
    get_current_user, get_current_active_user
)
from app.utils.email_service import send_lead_notification

# ==================== ROUTERS ====================

# Публичный роутер (API для фронтенда)
public_router = APIRouter(prefix="/api", tags=["public"])

# Защищенный роутер (Админ-панель)
admin_router = APIRouter(prefix="/admin", tags=["admin"])

# API роутер для админки
admin_api_router = APIRouter(prefix="/api/admin", tags=["admin-api"])

# OAuth2 схема для авторизации
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login", auto_error=False)


# ==================== PUBLIC API ====================

@public_router.get("/products", response_model=List[ProductResponse])
async def get_products(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """
    Получить список активных товаров для главной страницы.
    Возвращает только товары с is_active=True.
    """
    result = await db.execute(
        select(Product)
        .where(Product.is_active == True)
        .order_by(Product.id)
        .offset(skip)
        .limit(limit)
    )
    products = result.scalars().all()
    return products


@public_router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    """Получить конкретный товар по ID"""
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Товар не найден"
        )
    return product


@public_router.post("/leads", response_model=MessageResponse)
async def create_lead(lead: LeadCreate, db: AsyncSession = Depends(get_db)):
    """
    Создать новую заявку с сайта.
    Отправляет уведомление менеджеру на email.
    """
    # Создаем заявку
    new_lead = Lead(
        name=lead.name,
        phone=lead.phone,
        product_id=lead.product_id,
        status="Новая"
    )
    db.add(new_lead)
    await db.commit()
    await db.refresh(new_lead)
    
    # Загружаем информацию о товаре для уведомления
    product_name = None
    if lead.product_id:
        result = await db.execute(
            select(Product).where(Product.id == lead.product_id)
        )
        product = result.scalar_one_or_none()
        if product:
            product_name = product.name
    
    # Отправляем уведомление менеджеру (асинхронно, не блокируя ответ)
    try:
        await send_lead_notification(
            lead_name=lead.name,
            lead_phone=lead.phone,
            product_name=product_name
        )
    except Exception as e:
        # Логируем ошибку, но не прерываем выполнение
        print(f"Ошибка отправки email: {e}")
    
    return MessageResponse(
        message="Заявка успешно отправлена! Мы свяжемся с вами в ближайшее время.",
        success=True
    )


@public_router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Авторизация пользователя (администратора).
    Возвращает JWT токен для доступа к админ-панели.
    """
    # Ищем пользователя по email
    result = await db.execute(
        select(User).where(User.email == form_data.username)
    )
    user = result.scalar_one_or_none()
    
    # Проверяем существование пользователя и пароль
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Создаем токен доступа
    access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return Token(access_token=access_token)


# ==================== ADMIN API ====================

@admin_api_router.get("/products", response_model=List[ProductResponse])
async def admin_get_products(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Получить все товары (для админ-панели).
    Требуется авторизация.
    """
    query = select(Product).order_by(Product.id)
    if active_only:
        query = query.where(Product.is_active == True)
    
    result = await db.execute(query.offset(skip).limit(limit))
    products = result.scalars().all()
    return products


@admin_api_router.post("/products", response_model=ProductResponse)
async def admin_create_product(
    product: ProductCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Создать новый товар (админ-панель)"""
    new_product = Product(
        name=product.name,
        description=product.description,
        price=product.price,
        image_url=product.image_url,
        is_active=product.is_active
    )
    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)
    return new_product


@admin_api_router.put("/products/{product_id}", response_model=ProductResponse)
async def admin_update_product(
    product_id: int,
    product: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Обновить товар (админ-панель)"""
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    db_product = result.scalar_one_or_none()
    
    if not db_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Товар не найден"
        )
    
    # Обновляем только переданные поля
    update_data = product.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_product, field, value)
    
    await db.commit()
    await db.refresh(db_product)
    return db_product


@admin_api_router.delete("/products/{product_id}", response_model=MessageResponse)
async def admin_delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Удалить товар (админ-панель)"""
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Товар не найден"
        )
    
    await db.delete(product)
    await db.commit()
    return MessageResponse(message="Товар успешно удален")


@admin_api_router.post("/products/upload-image")
async def admin_upload_product_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user)
):
    """Загрузить изображение товара"""
    # Проверяем тип файла
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Допустимы только изображения (JPEG, PNG, WebP, GIF)"
        )
    
    # Создаем директорию если её нет
    upload_dir = "app/static/img/products"
    os.makedirs(upload_dir, exist_ok=True)
    
    # Генерируем уникальное имя файла
    import uuid
    file_ext = os.path.splitext(file.filename)[1]
    filename = f"{uuid.uuid4()}{file_ext}"
    filepath = os.path.join(upload_dir, filename)
    
    # Сохраняем файл
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {"image_url": f"/static/img/products/{filename}"}


@admin_api_router.get("/leads", response_model=List[LeadResponse])
async def admin_get_leads(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Получить список заявок (для админ-панели).
    Можно фильтровать по статусу.
    """
    query = select(Lead).options(selectinload(Lead.product)).order_by(Lead.created_at.desc())
    
    if status_filter:
        query = query.where(Lead.status == status_filter)
    
    result = await db.execute(query.offset(skip).limit(limit))
    leads = result.scalars().all()
    return leads


@admin_api_router.put("/leads/{lead_id}", response_model=LeadResponse)
async def admin_update_lead_status(
    lead_id: int,
    lead_update: LeadUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Обновить статус заявки (админ-панель)"""
    result = await db.execute(
        select(Lead).where(Lead.id == lead_id).options(selectinload(Lead.product))
    )
    lead = result.scalar_one_or_none()
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заявка не найдена"
        )
    
    lead.status = lead_update.status
    await db.commit()
    await db.refresh(lead)
    return lead


@admin_api_router.delete("/leads/{lead_id}", response_model=MessageResponse)
async def admin_delete_lead(
    lead_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Удалить заявку (админ-панель)"""
    result = await db.execute(
        select(Lead).where(Lead.id == lead_id)
    )
    lead = result.scalar_one_or_none()
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заявка не найдена"
        )
    
    await db.delete(lead)
    await db.commit()
    return MessageResponse(message="Заявка успешно удалена")


@admin_api_router.get("/stats")
async def admin_get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Получить статистику для дашборда админ-панели"""
    # Количество товаров
    products_count = await db.execute(select(func.count(Product.id)))
    total_products = products_count.scalar()
    
    # Количество активных товаров
    active_products_count = await db.execute(
        select(func.count(Product.id)).where(Product.is_active == True)
    )
    active_products = active_products_count.scalar()
    
    # Количество заявок
    leads_count = await db.execute(select(func.count(Lead.id)))
    total_leads = leads_count.scalar()
    
    # Количество новых заявок
    new_leads_count = await db.execute(
        select(func.count(Lead.id)).where(Lead.status == "Новая")
    )
    new_leads = new_leads_count.scalar()
    
    return {
        "total_products": total_products,
        "active_products": active_products,
        "total_leads": total_leads,
        "new_leads": new_leads
    }


# ==================== ADMIN PANEL PAGES ====================

@admin_router.get("", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    """Главная страница админ-панели (редирект на товары)"""
    return RedirectResponse(url="/admin/products")


@admin_router.get("/login", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    """Страница авторизации админ-панели"""
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse("admin/login.html", {"request": request})


# Подключаем все роутеры в main.py
