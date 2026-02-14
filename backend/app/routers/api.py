"""
مسیرهای API
این فایل تمام endpointهای API را تعریف می‌کند.
"""
import os
import logging
from pathlib import Path
from typing import List
import shutil

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Form,
    BackgroundTasks
)
from fastapi.responses import StreamingResponse

from app.config import settings
from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    UploadResponse,
    DocumentsListResponse,
    DocumentInfo,
    HealthResponse,
    DeleteResponse,
    ErrorResponse
)
from app.services import RAGService

# تنظیم لاگر
logger = logging.getLogger(__name__)

# ایجاد router
router = APIRouter()

# نمونه سراسری سرویس RAG
rag_service = RAGService()


@router.get("/", response_model=dict)
async def root():
    """
    صفحه اصلی API
    """
    return {
        "message": "سیستم RAG فارسی",
        "version": settings.app_version,
        "docs": "/docs"
    }


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    بررسی سلامت سیستم
    """
    health = rag_service.health_check()
    
    return HealthResponse(
        status="healthy" if health['llm_available'] else "degraded",
        ollama_status=health['embedding']['connection'],
        vector_store_status=health['vector_store']['status'],
        documents_count=health['document_count'],
        version=settings.app_version
    )


@router.post(
    "/chat",
    response_model=ChatResponse,
    responses={500: {"model": ErrorResponse}}
)
async def chat(request: ChatRequest):
    """
    ارسال پیام و دریافت پاسخ از سیستم RAG
    """
    try:
        result = rag_service.query(
            question=request.message,
            session_id=request.session_id
        )
        
        return ChatResponse(
            response=result['response'],
            sources=result['sources'],
            session_id=result['session_id']
        )
        
    except Exception as e:
        logger.error(f"خطا در پردازش چت: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"خطا در پردازش درخواست: {str(e)}"
        )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    ارسال پیام و دریافت پاسخ جریانی
    """
    async def generate():
        for chunk in rag_service.query_stream(
            question=request.message,
            session_id=request.session_id
        ):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@router.post(
    "/upload",
    response_model=UploadResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}}
)
async def upload_document(file: UploadFile = File(...)):
    """
    آپلود و پردازش یک سند جدید
    """
    try:
        # بررسی پسوند فایل
        if not settings.is_allowed_extension(file.filename):
            raise HTTPException(
                status_code=400,
                detail=f"پسوند فایل مجاز نیست. پسوندهای مجاز: {settings.allowed_extensions}"
            )
        
        # ایجاد مسیر ذخیره
        upload_path = settings.get_upload_path()
        upload_path.mkdir(parents=True, exist_ok=True)
        
        file_path = upload_path / file.filename
        
        # ذخیره فایل
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # بررسی حجم فایل
        if file_path.stat().st_size > settings.max_file_size:
            file_path.unlink()
            raise HTTPException(
                status_code=400,
                detail=f"حجم فایل بیش از حد مجاز است ({settings.max_file_size // 1024 // 1024}MB)"
            )
        
        # پردازش و اضافه کردن به Vector Store
        result = rag_service.process_and_add_document(file_path)
        
        return UploadResponse(
            success=result['success'],
            filename=result['filename'],
            chunks_count=result['chunks_count'],
            message=result['message']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"خطا در آپلود فایل: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"خطا در پردازش فایل: {str(e)}"
        )


@router.get(
    "/documents",
    response_model=DocumentsListResponse
)
async def list_documents():
    """
    دریافت لیست اسناد ذخیره شده
    """
    try:
        documents = rag_service.get_documents_list()
        doc_list = []
        total_chunks = 0
        
        upload_path = settings.get_upload_path()
        
        for filename in documents:
            file_path = upload_path / filename
            file_size = file_path.stat().st_size if file_path.exists() else 0
            
            doc_info = rag_service.vector_store.get_document_info(filename)
            chunks_count = doc_info['chunks_count'] if doc_info else 0
            total_chunks += chunks_count
            
            doc_list.append(DocumentInfo(
                filename=filename,
                chunks_count=chunks_count,
                file_size=file_size
            ))
        
        return DocumentsListResponse(
            documents=doc_list,
            total_chunks=total_chunks
        )
        
    except Exception as e:
        logger.error(f"خطا در دریافت لیست اسناد: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"خطا در دریافت لیست اسناد: {str(e)}"
        )


@router.delete(
    "/documents/{filename}",
    response_model=DeleteResponse
)
async def delete_document(filename: str):
    """
    حذف یک سند از سیستم
    """
    try:
        # حذف از Vector Store
        success = rag_service.delete_document(filename)
        
        # حذف فایل فیزیکی
        upload_path = settings.get_upload_path()
        file_path = upload_path / filename
        
        if file_path.exists():
            file_path.unlink()
        
        if success:
            return DeleteResponse(
                success=True,
                message=f"سند {filename} با موفقیت حذف شد"
            )
        else:
            return DeleteResponse(
                success=False,
                message=f"سند {filename} یافت نشد"
            )
            
    except Exception as e:
        logger.error(f"خطا در حذف سند: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"خطا در حذف سند: {str(e)}"
        )


@router.delete(
    "/documents",
    response_model=DeleteResponse
)
async def clear_all_documents():
    """
    حذف تمام اسناد از سیستم
    """
    try:
        # حذف از Vector Store
        rag_service.clear_all_documents()
        
        # حذف فایل‌های فیزیکی
        upload_path = settings.get_upload_path()
        for file in upload_path.glob("*"):
            if file.is_file():
                file.unlink()
        
        return DeleteResponse(
            success=True,
            message="تمام اسناد با موفقیت حذف شدند"
        )
        
    except Exception as e:
        logger.error(f"خطا در حذف اسناد: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"خطا در حذف اسناد: {str(e)}"
        )
