from fastapi import FastAPI, Request, Depends, Form, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from contextlib import asynccontextmanager
from sqlalchemy.orm import selectinload
import os
import uuid
import shutil

from app.core.config import settings
from app.core.database import engine, AsyncSessionLocal, get_db, Base
from app.models.models import User, Product, Lead
from app.api.endpoints import public_router
from app.utils.auth import verify_password

UPLOAD_DIR = "app/static/img/products"
ABOUT_IMAGE_PATH = "app/static/img/about.jpg"
HERO_IMAGE_PATH = "app/static/img/hero.jpg"

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting Construction Store...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    print("Ready! http://127.0.0.1:8000")
    yield

app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))
app.include_router(public_router)

@app.get("/", response_class=HTMLResponse)
async def homepage(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.is_active == True))
    products = result.scalars().all()
    about_image_exists = os.path.exists(ABOUT_IMAGE_PATH)
    hero_image_exists = os.path.exists(HERO_IMAGE_PATH)
    return templates.TemplateResponse("index.html", {
        "request": request, 
        "products": products, 
        "app_name": settings.APP_NAME,
        "about_image_exists": about_image_exists,
        "hero_image_exists": hero_image_exists
    })

@app.get("/admin", response_class=HTMLResponse)
async def admin_redirect():
    return RedirectResponse(url="/admin/login", status_code=302)

@app.get("/admin/login", response_class=HTMLResponse)
async def login_page(request: Request, error: str = ""):
    return templates.TemplateResponse("admin/login.html", {"request": request, "app_name": settings.APP_NAME, "error": error})

@app.post("/admin/login", response_class=HTMLResponse)
async def login_submit(request: Request, email: str = Form(...), password: str = Form(...), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse("admin/login.html", {"request": request, "app_name": settings.APP_NAME, "error": "Invalid credentials"})
    response = RedirectResponse(url="/admin/products", status_code=303)
    response.set_cookie(key="logged_in", value="yes", httponly=False, max_age=86400)
    return response

@app.get("/admin/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    if not request.cookies.get("logged_in"):
        return RedirectResponse(url="/admin/login", status_code=302)
    about_exists = os.path.exists(ABOUT_IMAGE_PATH)
    hero_exists = os.path.exists(HERO_IMAGE_PATH)
    return templates.TemplateResponse("admin/settings.html", {
        "request": request, 
        "app_name": settings.APP_NAME,
        "about_exists": about_exists,
        "hero_exists": hero_exists
    })

@app.post("/admin/settings/about-image")
async def upload_about_image(image: UploadFile = File(...)):
    if image and image.filename:
        ext = os.path.splitext(image.filename)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
            with open(ABOUT_IMAGE_PATH, "wb") as f:
                shutil.copyfileobj(image.file, f)
    return RedirectResponse(url="/admin/settings", status_code=303)

@app.post("/admin/settings/hero-image")
async def upload_hero_image(image: UploadFile = File(...)):
    if image and image.filename:
        ext = os.path.splitext(image.filename)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
            with open(HERO_IMAGE_PATH, "wb") as f:
                shutil.copyfileobj(image.file, f)
    return RedirectResponse(url="/admin/settings", status_code=303)

@app.get("/admin/settings/delete-about-image")
async def delete_about_image():
    if os.path.exists(ABOUT_IMAGE_PATH):
        os.remove(ABOUT_IMAGE_PATH)
    return RedirectResponse(url="/admin/settings", status_code=303)

@app.get("/admin/settings/delete-hero-image")
async def delete_hero_image():
    if os.path.exists(HERO_IMAGE_PATH):
        os.remove(HERO_IMAGE_PATH)
    return RedirectResponse(url="/admin/settings", status_code=303)

@app.get("/admin/products", response_class=HTMLResponse)
async def products_page(request: Request, db: AsyncSession = Depends(get_db)):
    if not request.cookies.get("logged_in"):
        return RedirectResponse(url="/admin/login", status_code=302)
    result = await db.execute(select(Product).order_by(Product.id))
    products = result.scalars().all()
    return templates.TemplateResponse("admin/products_simple.html", {"request": request, "products": products, "app_name": settings.APP_NAME})

@app.get("/admin/products/edit/{pid}", response_class=HTMLResponse)
async def edit_product_page(pid: int, request: Request, db: AsyncSession = Depends(get_db)):
    if not request.cookies.get("logged_in"):
        return RedirectResponse(url="/admin/login", status_code=302)
    result = await db.execute(select(Product).where(Product.id == pid))
    product = result.scalar_one_or_none()
    if not product:
        return RedirectResponse(url="/admin/products", status_code=302)
    return templates.TemplateResponse("admin/edit_product.html", {"request": request, "product": product, "app_name": settings.APP_NAME})

@app.post("/admin/products/edit/{pid}")
async def edit_product_submit(pid: int, name: str = Form(...), description: str = Form(""), price: float = Form(...), is_active: str = Form(""), image: UploadFile = File(None), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == pid))
    product = result.scalar_one_or_none()
    if not product:
        return RedirectResponse(url="/admin/products", status_code=302)
    product.name = name
    product.description = description or None
    product.price = price
    product.is_active = (is_active == "on")
    if image and image.filename:
        ext = os.path.splitext(image.filename)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
            if product.image_url:
                try:
                    os.remove(os.path.join("app", product.image_url.lstrip("/")))
                except: pass
            filename = f"{uuid.uuid4()}{ext}"
            filepath = os.path.join(UPLOAD_DIR, filename)
            with open(filepath, "wb") as f:
                shutil.copyfileobj(image.file, f)
            product.image_url = f"/static/img/products/{filename}"
    await db.commit()
    return RedirectResponse(url="/admin/products", status_code=303)

@app.post("/admin/products/add")
async def add_product(name: str = Form(...), description: str = Form(""), price: float = Form(...), is_active: str = Form(""), image: UploadFile = File(None), db: AsyncSession = Depends(get_db)):
    image_url = None
    if image and image.filename:
        ext = os.path.splitext(image.filename)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
            filename = f"{uuid.uuid4()}{ext}"
            filepath = os.path.join(UPLOAD_DIR, filename)
            with open(filepath, "wb") as f:
                shutil.copyfileobj(image.file, f)
            image_url = f"/static/img/products/{filename}"
    product = Product(name=name, description=description or None, price=price, image_url=image_url, is_active=(is_active == "on"))
    db.add(product)
    await db.commit()
    return RedirectResponse(url="/admin/products", status_code=303)

@app.get("/admin/products/delete/{pid}")
async def delete_product(pid: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == pid))
    p = result.scalar_one_or_none()
    if p:
        if p.image_url:
            try:
                os.remove(os.path.join("app", p.image_url.lstrip("/")))
            except: pass
        await db.delete(p)
        await db.commit()
    return RedirectResponse(url="/admin/products", status_code=303)

@app.get("/admin/leads", response_class=HTMLResponse)
async def leads_page(request: Request, db: AsyncSession = Depends(get_db)):
    if not request.cookies.get("logged_in"):
        return RedirectResponse(url="/admin/login", status_code=302)
    result = await db.execute(select(Lead).options(selectinload(Lead.product)).order_by(Lead.created_at.desc()))
    leads = result.scalars().all()
    return templates.TemplateResponse("admin/leads_simple.html", {"request": request, "leads": leads, "app_name": settings.APP_NAME})

@app.get("/admin/leads/status/{lid}/{status}")
async def update_status(lid: int, status: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Lead).where(Lead.id == lid))
    lead = result.scalar_one_or_none()
    if lead:
        lead.status = status
        await db.commit()
    return RedirectResponse(url="/admin/leads", status_code=303)

@app.get("/admin/leads/delete/{lid}")
async def delete_lead(lid: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Lead).where(Lead.id == lid))
    lead = result.scalar_one_or_none()
    if lead:
        await db.delete(lead)
        await db.commit()
    return RedirectResponse(url="/admin/leads", status_code=303)

@app.get("/admin/logout")
async def logout():
    response = RedirectResponse(url="/admin/login", status_code=302)
    response.delete_cookie("logged_in")
    return response
