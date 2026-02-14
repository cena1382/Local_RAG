"""
سرویس بارگذاری اسناد
این کلاس مسئول بارگذاری و پردازش انواع مختلف فایل‌ها است.
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional
import os
import logging

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# Document Loaders
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
)

# تنظیم لاگر
logger = logging.getLogger(__name__)


class BaseDocumentLoader(ABC):
    """
    کلاس پایه برای بارگذاری اسناد
    از الگوی Abstract Factory برای پشتیبانی از انواع مختلف فایل‌ها استفاده می‌کند.
    """
    
    @abstractmethod
    def load(self, file_path: Path) -> List[Document]:
        """
        بارگذاری سند از مسیر داده شده
        
        Args:
            file_path: مسیر فایل
            
        Returns:
            لیستی از اشیاء Document
        """
        pass
    
    @staticmethod
    def get_loader(file_extension: str) -> 'BaseDocumentLoader':
        """
        بازگرداندن بارگذار مناسب بر اساس پسوند فایل
        
        Args:
            file_extension: پسوند فایل (بدون نقطه)
            
        Returns:
            نمونه‌ای از بارگذار مناسب
        """
        loaders = {
            'pdf': PDFDocumentLoader(),
            'txt': TextDocumentLoader(),
            'md': MarkdownDocumentLoader(),
            'docx': DocxDocumentLoader(),
        }
        
        loader = loaders.get(file_extension.lower())
        if loader is None:
            raise ValueError(f"پسوند {file_extension} پشتیبانی نمی‌شود")
        
        return loader


class PDFDocumentLoader(BaseDocumentLoader):
    """بارگذار فایل‌های PDF"""
    
    def load(self, file_path: Path) -> List[Document]:
        try:
            loader = PyPDFLoader(str(file_path))
            documents = loader.load()
            logger.info(f"فایل PDF بارگذاری شد: {file_path.name}")
            return documents
        except Exception as e:
            logger.error(f"خطا در بارگذاری PDF {file_path}: {e}")
            raise


class TextDocumentLoader(BaseDocumentLoader):
    """بارگذار فایل‌های متنی TXT"""
    
    def load(self, file_path: Path) -> List[Document]:
        try:
            # تلاش برای تشخیص encoding
            encodings = ['utf-8', 'utf-16', 'windows-1256', 'iso-8859-6']
            
            for encoding in encodings:
                try:
                    loader = TextLoader(str(file_path), encoding=encoding)
                    documents = loader.load()
                    logger.info(f"فایل متنی بارگذاری شد: {file_path.name}")
                    return documents
                except UnicodeDecodeError:
                    continue
            
            raise UnicodeDecodeError("نمی‌توان encoding فایل را تشخیص داد")
            
        except Exception as e:
            logger.error(f"خطا در بارگذاری فایل متنی {file_path}: {e}")
            raise


class MarkdownDocumentLoader(BaseDocumentLoader):
    """بارگذار فایل‌های Markdown"""
    
    def load(self, file_path: Path) -> List[Document]:
        try:
            loader = UnstructuredMarkdownLoader(str(file_path))
            documents = loader.load()
            logger.info(f"فایل Markdown بارگذاری شد: {file_path.name}")
            return documents
        except Exception as e:
            logger.error(f"خطا در بارگذاری Markdown {file_path}: {e}")
            raise


class DocxDocumentLoader(BaseDocumentLoader):
    """بارگذار فایل‌های Word (DOCX)"""
    
    def load(self, file_path: Path) -> List[Document]:
        try:
            from docx import Document as DocxDocument
            
            doc = DocxDocument(str(file_path))
            text_parts = []
            
            # استخراج متن از پاراگراف‌ها
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # استخراج متن از جداول
            for table in doc.tables:
                for row in table.rows:
                    row_text = ' | '.join(cell.text.strip() for cell in row.cells)
                    if row_text.strip():
                        text_parts.append(row_text)
            
            full_text = '\n\n'.join(text_parts)
            
            # ایجاد Document با metadata
            document = Document(
                page_content=full_text,
                metadata={
                    'source': str(file_path),
                    'filename': file_path.name,
                    'type': 'docx'
                }
            )
            
            logger.info(f"فایل DOCX بارگذاری شد: {file_path.name}")
            return [document]
            
        except ImportError:
            logger.error("کتابخانه python-docx نصب نیست")
            raise
        except Exception as e:
            logger.error(f"خطا در بارگذاری DOCX {file_path}: {e}")
            raise


class DocumentLoaderService:
    """
    سرویس اصلی بارگذاری و پردازش اسناد
    این کلاس هماهنگ‌کننده بارگذاری، تقسیم و پردازش اسناد است.
    """
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):
        """
        مقداردهی اولیه سرویس
        
        Args:
            chunk_size: اندازه هر قطعه متن
            chunk_overlap: میزان همپوشانی بین قطعات
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # ایجاد text splitter برای زبان فارسی
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=[
                "\n\n\n",  # بخش‌های اصلی
                "\n\n",    # پاراگراف‌ها
                "\n",      # خطوط
                "۔",       # نقطه فارسی
                "۔",       # نقطه عربی
                ".",       # نقطه انگلیسی
                " ",       # فاصله
                ""         # کاراکتر به کاراکتر
            ]
        )
    
    def load_document(self, file_path: Path) -> List[Document]:
        """
        بارگذاری یک سند از مسیر داده شده
        
        Args:
            file_path: مسیر فایل
            
        Returns:
            لیستی از قطعات سند
        """
        if not file_path.exists():
            raise FileNotFoundError(f"فایل یافت نشد: {file_path}")
        
        # دریافت پسوند فایل
        file_extension = file_path.suffix.lower().replace('.', '')
        
        # دریافت بارگذار مناسب
        loader = BaseDocumentLoader.get_loader(file_extension)
        
        # بارگذاری سند
        documents = loader.load(file_path)
        
        # افزودن metadata
        for doc in documents:
            doc.metadata['filename'] = file_path.name
            doc.metadata['file_path'] = str(file_path)
            doc.metadata['file_type'] = file_extension
        
        return documents
    
    def split_documents(
        self,
        documents: List[Document]
    ) -> List[Document]:
        """
        تقسیم اسناد به قطعات کوچکتر
        
        Args:
            documents: لیست اسناد
            
        Returns:
            لیست قطعات تقسیم شده
        """
        chunks = self.text_splitter.split_documents(documents)
        
        # اضافه کردن شماره قطعه به metadata
        for i, chunk in enumerate(chunks):
            chunk.metadata['chunk_id'] = i
        
        logger.info(f"اسناد به {len(chunks)} قطعه تقسیم شدند")
        return chunks
    
    def process_file(self, file_path: Path) -> List[Document]:
        """
        پردازش کامل یک فایل (بارگذاری + تقسیم)
        
        Args:
            file_path: مسیر فایل
            
        Returns:
            لیست قطعات آماده برای ذخیره در Vector Store
        """
        # بارگذاری سند
        documents = self.load_document(file_path)
        
        # تقسیم به قطعات
        chunks = self.split_documents(documents)
        
        logger.info(f"فایل {file_path.name} پردازش شد: {len(chunks)} قطعه")
        return chunks
    
    def get_file_info(self, file_path: Path) -> dict:
        """
        دریافت اطلاعات فایل
        
        Args:
            file_path: مسیر فایل
            
        Returns:
            دیکشنری شامل اطلاعات فایل
        """
        stat = file_path.stat()
        return {
            'filename': file_path.name,
            'size': stat.st_size,
            'modified': stat.st_mtime,
            'extension': file_path.suffix.lower()
        }
