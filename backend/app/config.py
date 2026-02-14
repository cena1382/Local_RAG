"""
تنظیمات اصلی برنامه
این فایل تمام تنظیمات قابل تنظیم برنامه را در یک کلاس مدیریت می‌کند.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
from pathlib import Path


class Settings(BaseSettings):
    """
    کلاس تنظیمات اصلی برنامه
    
    تمام تنظیمات قابل تنظیم از طریق متغیرهای محیطی یا فایل .env
    """
    
    # تنظیمات سرور
    app_name: str = Field(default="سیستم RAG فارسی", description="نام برنامه")
    app_version: str = Field(default="1.0.0", description="نسخه برنامه")
    debug: bool = Field(default=False, description="حالت دیباگ")
    host: str = Field(default="0.0.0.0", description="آدرس میزبان")
    port: int = Field(default=8000, description="پورت سرور")
    
    # تنظیمات Ollama
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="آدرس پایگاه Ollama"
    )
    ollama_model: str = Field(
        default="deepseek-r1:8b",
        description="مدل زبانی اصلی"
    )
    ollama_embedding_model: str = Field(
        default="qwen3-embedding:0.6b",
        description="مدل امبدینگ"
    )
    
    # تنظیمات RAG
    chunk_size: int = Field(default=1000, description="اندازه هر قطعه متن")
    chunk_overlap: int = Field(default=200, description="همپوشانی قطعات")
    retrieval_k: int = Field(default=4, description="تعداد اسناد بازیابی شده")
    
    # تنظیمات Vector Store
    vector_db_path: str = Field(
        default="./vector_db",
        description="مسیر ذخیره پایگاه داده برداری"
    )
    collection_name: str = Field(
        default="documents",
        description="نام کالکشن در ChromaDB"
    )
    
    # تنظیمات آپلود فایل
    upload_dir: str = Field(
        default="./uploads",
        description="مسیر ذخیره فایل‌های آپلود شده"
    )
    max_file_size: int = Field(
        default=50 * 1024 * 1024,  # 50MB
        description="حداکثر حجم فایل به بایت"
    )
    allowed_extensions: List[str] = Field(
        default=["pdf", "txt", "docx", "md"],
        description="پسوندهای مجاز"
    )
    
    # تنظیمات Chat
    max_tokens: int = Field(default=2048, description="حداکثر توکن‌های تولید شده")
    temperature: float = Field(default=0.7, description="دمای مدل")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def get_upload_path(self) -> Path:
        """بازگرداندن مسیر کامل دایرکتوری آپلود"""
        return Path(self.upload_dir).resolve()
    
    def get_vector_db_path(self) -> Path:
        """بازگرداندن مسیر کامل پایگاه داده برداری"""
        return Path(self.vector_db_path).resolve()
    
    def is_allowed_extension(self, filename: str) -> bool:
        """بررسی مجاز بودن پسوند فایل"""
        ext = filename.lower().split('.')[-1] if '.' in filename else ''
        return ext in self.allowed_extensions


# نمونه سراسری تنظیمات
settings = Settings()
