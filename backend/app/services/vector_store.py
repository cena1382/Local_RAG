"""
سرویس Vector Store
این کلاس مسئول مدیریت پایگاه داده برداری با استفاده از ChromaDB است.
"""
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path
import shutil

from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma

from app.config import settings
from app.services.embedding_service import EmbeddingService

# تنظیم لاگر
logger = logging.getLogger(__name__)


class VectorStoreService:
    """
    سرویس مدیریت Vector Store
    مسئول ذخیره، بازیابی و مدیریت اسناد در پایگاه داده برداری
    """
    
    def __init__(
        self,
        embedding_service: Optional[EmbeddingService] = None,
        persist_directory: Optional[str] = None,
        collection_name: Optional[str] = None
    ):
        """
        مقداردهی اولیه سرویس Vector Store
        
        Args:
            embedding_service: سرویس امبدینگ
            persist_directory: مسیر ذخیره پایگاه داده
            collection_name: نام کالکشن
        """
        self.embedding_service = embedding_service or EmbeddingService()
        self.persist_directory = persist_directory or settings.vector_db_path
        self.collection_name = collection_name or settings.collection_name
        
        # ایجاد دایرکتوری در صورت عدم وجود
        Path(self.persist_directory).mkdir(parents=True, exist_ok=True)
        
        # نمونه Vector Store
        self._vector_store: Optional[Chroma] = None
        
        # کش filenames
        self._document_index: Dict[str, List[str]] = {}
        
        logger.info(f"سرویس Vector Store مقداردهی شد: {self.persist_directory}")
    
    @property
    def vector_store(self) -> Chroma:
        """
        دریافت نمونه Vector Store (Lazy Loading)
        
        Returns:
            نمونه Chroma Vector Store
        """
        if self._vector_store is None:
            self._vector_store = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embedding_service.get_langchain_embeddings(),
                collection_name=self.collection_name
            )
            self._rebuild_index()
        
        return self._vector_store
    
    def _rebuild_index(self) -> None:
        """
        بازسازی ایندکس اسناد از Vector Store موجود
        """
        try:
            # دریافت تمام اسناد
            docs = self.vector_store.get()
            
            if docs and docs.get('metadatas'):
                for i, metadata in enumerate(docs['metadatas']):
                    filename = metadata.get('filename', 'unknown')
                    chunk_id = metadata.get('chunk_id', i)
                    
                    if filename not in self._document_index:
                        self._document_index[filename] = []
                    self._document_index[filename].append(str(chunk_id))
                
                logger.info(f"ایندکس بازسازی شد: {len(self._document_index)} سند")
                
        except Exception as e:
            logger.warning(f"خطا در بازسازی ایندکس: {e}")
    
    def add_documents(
        self,
        documents: List[Document],
        filename: Optional[str] = None
    ) -> int:
        """
        اضافه کردن اسناد به Vector Store
        
        Args:
            documents: لیست اسناد برای اضافه کردن
            filename: نام فایل (برای ایندکس)
            
        Returns:
            تعداد اسناد اضافه شده
        """
        try:
            # افزودن اسناد به Vector Store
            ids = self.vector_store.add_documents(documents)
            
            # بروزرسانی ایندکس
            if filename:
                if filename not in self._document_index:
                    self._document_index[filename] = []
                self._document_index[filename].extend(ids)
            
            # ذخیره تغییرات
            self.vector_store.persist()
            
            logger.info(f"{len(documents)} سند به Vector Store اضافه شد")
            return len(documents)
            
        except Exception as e:
            logger.error(f"خطا در اضافه کردن اسناد: {e}")
            raise
    
    def similarity_search(
        self,
        query: str,
        k: Optional[int] = None
    ) -> List[Document]:
        """
        جستجوی شباهت برای یک پرسش
        
        Args:
            query: متن پرسش
            k: تعداد نتایج (پیش‌فرض از تنظیمات)
            
        Returns:
            لیست اسناد مرتبط
        """
        k = k or settings.retrieval_k
        
        try:
            results = self.vector_store.similarity_search(
                query,
                k=k
            )
            
            logger.info(f"جستجو انجام شد: {len(results)} نتیجه")
            return results
            
        except Exception as e:
            logger.error(f"خطا در جستجو: {e}")
            raise
    
    def similarity_search_with_scores(
        self,
        query: str,
        k: Optional[int] = None
    ) -> List[tuple]:
        """
        جستجوی شباهت با امتیاز
        
        Args:
            query: متن پرسش
            k: تعداد نتایج
            
        Returns:
            لیست تاپل‌های (سند، امتیاز)
        """
        k = k or settings.retrieval_k
        
        try:
            results = self.vector_store.similarity_search_with_score(
                query,
                k=k
            )
            
            logger.info(f"جستجو با امتیاز انجام شد: {len(results)} نتیجه")
            return results
            
        except Exception as e:
            logger.error(f"خطا در جستجو با امتیاز: {e}")
            raise
    
    def delete_document(self, filename: str) -> bool:
        """
        حذف یک سند از Vector Store
        
        Args:
            filename: نام فایل برای حذف
            
        Returns:
            True اگر حذف موفق باشد
        """
        try:
            # دریافت IDs از ایندکس
            chunk_ids = self._document_index.get(filename, [])
            
            if not chunk_ids:
                # تلاش برای یافتن با metadata
                docs = self.vector_store.get(
                    where={"filename": filename}
                )
                
                if docs and docs.get('ids'):
                    chunk_ids = docs['ids']
            
            if chunk_ids:
                # حذف از Vector Store
                self.vector_store.delete(ids=chunk_ids)
                
                # حذف از ایندکس
                if filename in self._document_index:
                    del self._document_index[filename]
                
                # ذخیره تغییرات
                self.vector_store.persist()
                
                logger.info(f"سند {filename} حذف شد: {len(chunk_ids)} قطعه")
                return True
            
            logger.warning(f"سند {filename} یافت نشد")
            return False
            
        except Exception as e:
            logger.error(f"خطا در حذف سند: {e}")
            raise
    
    def clear_all(self) -> bool:
        """
        حذف تمام اسناد از Vector Store
        
        Returns:
            True اگر حذف موفق باشد
        """
        try:
            # حذف کل کالکشن
            self.vector_store.delete_collection()
            
            # باز ایجاد Vector Store
            self._vector_store = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embedding_service.get_langchain_embeddings(),
                collection_name=self.collection_name
            )
            
            # پاک کردن ایندکس
            self._document_index.clear()
            
            logger.info("تمام اسناد حذف شدند")
            return True
            
        except Exception as e:
            logger.error(f"خطا در حذف تمام اسناد: {e}")
            raise
    
    def get_document_count(self) -> int:
        """
        دریافت تعداد اسناد در Vector Store
        
        Returns:
            تعداد اسناد
        """
        try:
            # Chroma متد مستقیم ندارد، از ایندکس استفاده می‌کنیم
            total = sum(len(chunks) for chunks in self._document_index.values())
            
            # یا شمارش مستقیم
            docs = self.vector_store.get()
            if docs and docs.get('ids'):
                return len(docs['ids'])
            
            return total
            
        except Exception as e:
            logger.error(f"خطا در شمارش اسناد: {e}")
            return 0
    
    def get_documents_list(self) -> List[str]:
        """
        دریافت لیست نام فایل‌های ذخیره شده
        
        Returns:
            لیست نام فایل‌ها
        """
        return list(self._document_index.keys())
    
    def get_document_info(self, filename: str) -> Optional[Dict[str, Any]]:
        """
        دریافت اطلاعات یک سند
        
        Args:
            filename: نام فایل
            
        Returns:
            دیکشنری شامل اطلاعات سند
        """
        try:
            docs = self.vector_store.get(
                where={"filename": filename}
            )
            
            if docs and docs.get('ids'):
                return {
                    'filename': filename,
                    'chunks_count': len(docs['ids']),
                    'ids': docs['ids']
                }
            
            return None
            
        except Exception as e:
            logger.error(f"خطا در دریافت اطلاعات سند: {e}")
            return None
    
    def as_retriever(self, **kwargs):
        """
        تبدیل به Retriever برای استفاده در RAG Chain
        
        Args:
            **kwargs: پارامترهای اضافی
            
        Returns:
            VectorStoreRetriever
        """
        search_kwargs = kwargs.get('search_kwargs', {})
        if 'k' not in search_kwargs:
            search_kwargs['k'] = settings.retrieval_k
        
        return self.vector_store.as_retriever(
            search_kwargs=search_kwargs
        )
    
    def health_check(self) -> dict:
        """
        بررسی سلامت Vector Store
        
        Returns:
            دیکشنری شامل وضعیت
        """
        try:
            doc_count = self.get_document_count()
            
            return {
                'status': 'healthy',
                'document_count': doc_count,
                'persist_directory': self.persist_directory,
                'collection_name': self.collection_name
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e)
            }
