"""
مدل‌های Pydantic برای درخواست و پاسخ API
این فایل تمام ساختارهای داده‌ای مورد نیاز برای ارتباط با API را تعریف می‌کند.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ChatRequest(BaseModel):
    """
    مدل درخواست چت
    برای ارسال پیام کاربر به سیستم RAG استفاده می‌شود.
    """
    message: str = Field(
        ...,
        description="پیام کاربر",
        min_length=1,
        max_length=4000
    )
    session_id: Optional[str] = Field(
        default=None,
        description="شناسه جلسه برای حفظ تاریخچه چت"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "درباره اسناد آپلود شده توضیح بده",
                "session_id": "session_123"
            }
        }


class ChatResponse(BaseModel):
    """
    مدل پاسخ چت
    پاسخ تولید شده توسط سیستم RAG را برمی‌گرداند.
    """
    response: str = Field(
        ...,
        description="پاسخ تولید شده توسط مدل"
    )
    sources: List[str] = Field(
        default_factory=list,
        description="منابع استفاده شده در پاسخ"
    )
    session_id: str = Field(
        ...,
        description="شناسه جلسه"
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="زمان تولید پاسخ"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "response": "بر اساس اسناد آپلود شده...",
                "sources": ["document1.pdf", "document2.txt"],
                "session_id": "session_123",
                "timestamp": "2024-01-15T10:30:00"
            }
        }


class UploadResponse(BaseModel):
    """
    مدل پاسخ آپلود فایل
    نتیجه آپلود و پردازش فایل را برمی‌گرداند.
    """
    success: bool = Field(
        ...,
        description="آیا آپلود موفق بود؟"
    )
    filename: str = Field(
        ...,
        description="نام فایل آپلود شده"
    )
    chunks_count: int = Field(
        default=0,
        description="تعداد قطعات استخراج شده"
    )
    message: str = Field(
        ...,
        description="پیام توضیحی"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "filename": "document.pdf",
                "chunks_count": 25,
                "message": "فایل با موفقیت پردازش شد"
            }
        }


class DocumentInfo(BaseModel):
    """
    مدل اطلاعات سند
    اطلاعاتی درباره یک سند ذخیره شده را نمایش می‌دهد.
    """
    filename: str = Field(..., description="نام فایل")
    chunks_count: int = Field(..., description="تعداد قطعات")
    file_size: int = Field(..., description="حجم فایل به بایت")
    upload_date: datetime = Field(
        default_factory=datetime.now,
        description="تاریخ آپلود"
    )


class DocumentsListResponse(BaseModel):
    """
    مدل پاسخ لیست اسناد
    لیست تمام اسناد ذخیره شده را برمی‌گرداند.
    """
    documents: List[DocumentInfo] = Field(
        default_factory=list,
        description="لیست اسناد"
    )
    total_chunks: int = Field(
        default=0,
        description="مجموع قطعات همه اسناد"
    )


class HealthResponse(BaseModel):
    """
    مدل پاسخ بررسی سلامت سیستم
    وضعیت سیستم و سرویس‌های مختلف را نمایش می‌دهد.
    """
    status: str = Field(
        default="healthy",
        description="وضعیت کلی سیستم"
    )
    ollama_status: str = Field(
        ...,
        description="وضعیت اتصال به Ollama"
    )
    vector_store_status: str = Field(
        ...,
        description="وضعیت پایگاه داده برداری"
    )
    documents_count: int = Field(
        default=0,
        description="تعداد اسناد ذخیره شده"
    )
    version: str = Field(
        ...,
        description="نسخه برنامه"
    )


class DeleteResponse(BaseModel):
    """
    مدل پاسخ حذف سند
    نتیجه حذف سند را برمی‌گرداند.
    """
    success: bool = Field(..., description="آیا حذف موفق بود؟")
    message: str = Field(..., description="پیام توضیحی")


class ErrorResponse(BaseModel):
    """
    مدل پاسخ خطا
    برای بازگرداندن خطاها به کلاینت استفاده می‌شود.
    """
    error: str = Field(..., description="پیام خطا")
    detail: Optional[str] = Field(
        default=None,
        description="جزئیات خطا"
    )
