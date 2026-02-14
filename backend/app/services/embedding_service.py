"""
سرویس امبدینگ
این کلاس مسئول تولید بردارهای امبدینگ با استفاده از Ollama است.
"""
import logging
from typing import List, Optional
import requests

from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings

from app.config import settings

# تنظیم لاگر
logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    سرویس مدیریت امبدینگ
    مسئول تولید و مدیریت بردارهای امبدینگ برای اسناد و پرسش‌ها
    """
    
    def __init__(
        self,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        """
        مقداردهی اولیه سرویس امبدینگ
        
        Args:
            model_name: نام مدل امبدینگ (پیش‌فرض از تنظیمات)
            base_url: آدرس پایگاه Ollama (پیش‌فرض از تنظیمات)
        """
        self.model_name = model_name or settings.ollama_embedding_model
        self.base_url = base_url or settings.ollama_base_url
        
        # ایجاد نمونه OllamaEmbeddings
        self._embeddings: Optional[OllamaEmbeddings] = None
        
        logger.info(f"سرویس امبدینگ مقداردهی شد: {self.model_name}")
    
    @property
    def embeddings(self) -> OllamaEmbeddings:
        """
        دریافت نمونه OllamaEmbeddings (Lazy Loading)
        
        Returns:
            نمونه OllamaEmbeddings
        """
        if self._embeddings is None:
            self._embeddings = OllamaEmbeddings(
                model=self.model_name,
                base_url=self.base_url
            )
        return self._embeddings
    
    def check_connection(self) -> bool:
        """
        بررسی اتصال به سرویس Ollama
        
        Returns:
            True اگر اتصال برقرار باشد
        """
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            
            if response.status_code == 200:
                logger.info("اتصال به Ollama برقرار است")
                return True
            return False
            
        except requests.exceptions.RequestException as e:
            logger.error(f"خطا در اتصال به Ollama: {e}")
            return False
    
    def check_model_availability(self) -> bool:
        """
        بررسی وجود مدل امبدینگ
        
        Returns:
            True اگر مدل موجود باشد
        """
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m.get('name', '') for m in models]
                
                # بررسی وجود مدل (با یا بدون tag)
                model_available = any(
                    self.model_name in name or name.startswith(self.model_name.split(':')[0])
                    for name in model_names
                )
                
                if model_available:
                    logger.info(f"مدل {self.model_name} موجود است")
                else:
                    logger.warning(f"مدل {self.model_name} یافت نشد")
                    logger.info(f"مدل‌های موجود: {model_names}")
                
                return model_available
            
            return False
            
        except requests.exceptions.RequestException as e:
            logger.error(f"خطا در بررسی مدل: {e}")
            return False
    
    def embed_query(self, query: str) -> List[float]:
        """
        تولید امبدینگ برای یک پرسش
        
        Args:
            query: متن پرسش
            
        Returns:
            بردار امبدینگ
        """
        try:
            embedding = self.embeddings.embed_query(query)
            logger.debug(f"امبدینگ تولید شد: {len(embedding)} بعد")
            return embedding
            
        except Exception as e:
            logger.error(f"خطا در تولید امبدینگ: {e}")
            raise
    
    def embed_documents(self, documents: List[Document]) -> List[List[float]]:
        """
        تولید امبدینگ برای لیستی از اسناد
        
        Args:
            documents: لیست اسناد
            
        Returns:
            لیست بردارهای امبدینگ
        """
        try:
            texts = [doc.page_content for doc in documents]
            embeddings = self.embeddings.embed_documents(texts)
            
            logger.info(f"امبدینگ برای {len(embeddings)} سند تولید شد")
            return embeddings
            
        except Exception as e:
            logger.error(f"خطا در تولید امبدینگ اسناد: {e}")
            raise
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        تولید امبدینگ برای لیستی از متن‌ها
        
        Args:
            texts: لیست متن‌ها
            
        Returns:
            لیست بردارهای امبدینگ
        """
        try:
            embeddings = self.embeddings.embed_documents(texts)
            logger.info(f"امبدینگ برای {len(embeddings)} متن تولید شد")
            return embeddings
            
        except Exception as e:
            logger.error(f"خطا در تولید امبدینگ متن‌ها: {e}")
            raise
    
    def get_embedding_dimension(self) -> int:
        """
        دریافت ابعاد بردار امبدینگ
        
        Returns:
            تعداد ابعاد بردار
        """
        # یک متن نمونه برای تشخیص ابعاد
        sample_embedding = self.embed_query("تست")
        return len(sample_embedding)
    
    def get_langchain_embeddings(self) -> OllamaEmbeddings:
        """
        دریافت نمونه LangChain Embeddings برای استفاده در Vector Store
        
        Returns:
            نمونه OllamaEmbeddings
        """
        return self.embeddings
    
    def health_check(self) -> dict:
        """
        بررسی سلامت سرویس امبدینگ
        
        Returns:
            دیکشنری شامل وضعیت سرویس
        """
        connection_ok = self.check_connection()
        model_available = self.check_model_availability() if connection_ok else False
        
        return {
            'connection': 'connected' if connection_ok else 'disconnected',
            'model': self.model_name,
            'model_available': model_available,
            'base_url': self.base_url
        }
