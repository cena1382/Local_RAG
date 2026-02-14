"""
نقطه ورود اصلی برنامه FastAPI
این فایل سرور API را پیکربندی و راه‌اندازی می‌کند.
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routers import router as api_router

# تنظیم لاگر
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    مدیریت چرخه حیات برنامه
    اجرای کدهای راه‌اندازی و پاکسازی
    """
    # راه‌اندازی
    logger.info("🚀 در حال راه‌اندازی سیستم RAG...")
    
    # ایجاد دایرکتوری‌های مورد نیاز
    settings.get_upload_path().mkdir(parents=True, exist_ok=True)
    settings.get_vector_db_path().mkdir(parents=True, exist_ok=True)
    
    logger.info(f"📁 دایرکتوری آپلود: {settings.upload_dir}")
    logger.info(f"📊 دایرکتوری Vector DB: {settings.vector_db_path}")
    logger.info(f"🤖 مدل اصلی: {settings.ollama_model}")
    logger.info(f"🔤 مدل امبدینگ: {settings.ollama_embedding_model}")
    
    yield
    
    # پاکسازی
    logger.info("👋 خاموش کردن سیستم RAG...")


# ایجاد برنامه FastAPI
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    ## سیستم RAG فارسی
    
    یک سیستم RAG (Retrieval Augmented Generation) کامل با قابلیت‌های:
    
    - 📄 پشتیبانی از فایل‌های PDF, TXT, DOCX, MD
    - 🤖 استفاده از مدل‌های Ollama
    - 💬 چت با حافظه
    - 📊 پایگاه داده برداری ChromaDB
    
    ### نحوه استفاده:
    
    1. فایل‌های خود را از طریق `/upload` آپلود کنید
    2. سوال خود را از طریق `/chat` بپرسید
    3. از `/documents` برای مدیریت اسناد استفاده کنید
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# تنظیم CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # در محیط تولید محدود کنید
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# مونت کردن فایل‌های استاتیک فرانت‌اند
frontend_path = Path(__file__).parent.parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")
    logger.info(f"🌐 فایل‌های استاتیک مونت شدند: {frontend_path}")

# ثبت مسیرهای API
app.include_router(api_router, prefix="/api")


@app.get("/")
async def serve_frontend():
    """
    سرو فایل HTML اصلی
    """
    from fastapi.responses import FileResponse
    
    index_path = frontend_path / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    
    return {
        "message": "سیستم RAG فارسی",
        "docs": "/docs",
        "api": "/api"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="debug" if settings.debug else "info"
    )
