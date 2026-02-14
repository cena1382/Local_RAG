"""
سرویس اصلی RAG
این کلاس مسئول هماهنگی بین تمام سرویس‌ها برای ایجاد یک سیستم RAG کامل است.
"""
import logging
from typing import List, Optional, Dict, Any, Generator
import uuid
from pathlib import Path

from langchain_core.documents import Document
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate

from app.config import settings
from app.services.document_loader import DocumentLoaderService
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorStoreService

# تنظیم لاگر
logger = logging.getLogger(__name__)


class RAGService:
    """
    سرویس اصلی RAG (Retrieval Augmented Generation)
    مسئول هماهنگی بین بارگذاری اسناد، امبدینگ، بازیابی و تولید پاسخ
    """
    
    # تمپلیت پیش‌فرض برای فارسی
    DEFAULT_PROMPT_TEMPLATE = """شما یک دستیار هوشمند فارسی زبان هستید که به سوالات کاربران بر اساس اسناد ارائه شده پاسخ می‌دهید.

قوانین پاسخگویی:
۱. پاسخ‌های خود را به زبان فارسی و با لحن رسمی و محترمانه بدهید.
۲. فقط از اطلاعات موجود در اسناد استفاده کنید و اطلاعات ساختگی نکنید.
۳. اگر اطلاعات کافی در اسناد وجود ندارد، صادقانه اعلام کنید.
۴. در صورت امکان، به بخش‌های مرتبط سند اشاره کنید.

متن‌های مرتبط از اسناد:
{context}

سوال کاربر: {question}

پاسخ:"""
    
    def __init__(
        self,
        model_name: Optional[str] = None,
        embedding_service: Optional[EmbeddingService] = None,
        vector_store: Optional[VectorStoreService] = None,
        document_loader: Optional[DocumentLoaderService] = None
    ):
        """
        مقداردهی اولیه سرویس RAG
        
        Args:
            model_name: نام مدل زبانی
            embedding_service: سرویس امبدینگ
            vector_store: سرویس Vector Store
            document_loader: سرویس بارگذاری اسناد
        """
        self.model_name = model_name or settings.ollama_model
        
        # مقداردهی سرویس‌ها
        self.embedding_service = embedding_service or EmbeddingService()
        self.vector_store = vector_store or VectorStoreService(
            embedding_service=self.embedding_service
        )
        self.document_loader = document_loader or DocumentLoaderService()
        
        # مدل زبانی
        self._llm: Optional[OllamaLLM] = None
        
        # حافظه گفتگو (لیست پیام‌ها)
        self._conversations: Dict[str, List[Dict[str, str]]] = {}
        
        # تمپلیت پرامپت
        self.prompt_template = PromptTemplate(
            template=self.DEFAULT_PROMPT_TEMPLATE,
            input_variables=["context", "question"]
        )
        
        logger.info(f"سرویس RAG مقداردهی شد: {self.model_name}")
    
    @property
    def llm(self) -> OllamaLLM:
        """
        دریافت مدل زبانی (Lazy Loading)
        
        Returns:
            نمونه OllamaLLM
        """
        if self._llm is None:
            self._llm = OllamaLLM(
                model=self.model_name,
                base_url=settings.ollama_base_url,
                temperature=settings.temperature,
                num_predict=settings.max_tokens
            )
        return self._llm
    
    def process_and_add_document(self, file_path: Path) -> Dict[str, Any]:
        """
        پردازش و اضافه کردن یک سند به سیستم
        
        Args:
            file_path: مسیر فایل
            
        Returns:
            دیکشنری شامل اطلاعات پردازش
        """
        try:
            # پردازش فایل
            chunks = self.document_loader.process_file(file_path)
            
            # اضافه کردن به Vector Store
            added_count = self.vector_store.add_documents(
                chunks,
                filename=file_path.name
            )
            
            return {
                'success': True,
                'filename': file_path.name,
                'chunks_count': added_count,
                'message': 'سند با موفقیت پردازش و اضافه شد'
            }
            
        except Exception as e:
            logger.error(f"خطا در پردازش سند {file_path}: {e}")
            return {
                'success': False,
                'filename': file_path.name,
                'chunks_count': 0,
                'message': f'خطا در پردازش: {str(e)}'
            }
    
    def get_or_create_session(self, session_id: Optional[str] = None) -> str:
        """
        دریافت یا ایجاد یک جلسه چت
        
        Args:
            session_id: شناسه جلسه (در صورت عدم ارائه، ایجاد می‌شود)
            
        Returns:
            شناسه جلسه
        """
        if session_id is None:
            session_id = str(uuid.uuid4())
        
        if session_id not in self._conversations:
            self._conversations[session_id] = []
            logger.info(f"جلسه جدید ایجاد شد: {session_id}")
        
        return session_id
    
    def query(
        self,
        question: str,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        پرسش از سیستم RAG
        
        Args:
            question: سوال کاربر
            session_id: شناسه جلسه
            
        Returns:
            دیکشنری شامل پاسخ و منابع
        """
        try:
            # دریافت یا ایجاد جلسه
            session_id = self.get_or_create_session(session_id)
            
            # بازیابی اسناد مرتبط
            relevant_docs = self.vector_store.similarity_search(question)
            
            # استخراج منابع
            sources = list(set(
                doc.metadata.get('filename', 'نامشخص')
                for doc in relevant_docs
            ))
            
            # ایجاد context
            context = "\n\n---\n\n".join(
                doc.page_content for doc in relevant_docs
            )
            
            # ایجاد پرامپت
            prompt = self.prompt_template.format(
                context=context,
                question=question
            )
            
            # دریافت پاسخ از مدل
            response = self.llm.invoke(prompt)
            
            # ذخیره در حافظه
            self._conversations[session_id].append({"role": "user", "content": question})
            self._conversations[session_id].append({"role": "assistant", "content": response})
            
            logger.info(f"پاسخ تولید شد برای جلسه {session_id}")
            
            return {
                'response': response,
                'sources': sources,
                'session_id': session_id
            }
            
        except Exception as e:
            logger.error(f"خطا در پاسخگویی: {e}")
            raise
    
    def query_stream(
        self,
        question: str,
        session_id: Optional[str] = None
    ) -> Generator[str, None, None]:
        """
        پرسش با پاسخ جریانی (Streaming)
        
        Args:
            question: سوال کاربر
            session_id: شناسه جلسه
            
        Yields:
            تکه‌های پاسخ
        """
        try:
            # دریافت یا ایجاد جلسه
            session_id = self.get_or_create_session(session_id)
            
            # بازیابی اسناد مرتبط
            relevant_docs = self.vector_store.similarity_search(question)
            
            # ایجاد context
            context = "\n\n---\n\n".join(
                doc.page_content for doc in relevant_docs
            )
            
            # ایجاد پرامپت
            prompt = self.prompt_template.format(
                context=context,
                question=question
            )
            
            # پاسخ جریانی
            full_response = ""
            for chunk in self.llm.stream(prompt):
                full_response += chunk
                yield chunk
            
            # ذخیره در حافظه
            self._conversations[session_id].append({"role": "user", "content": question})
            self._conversations[session_id].append({"role": "assistant", "content": full_response})
            
        except Exception as e:
            logger.error(f"خطا در پاسخگویی جریانی: {e}")
            yield f"خطا: {str(e)}"
    
    def delete_document(self, filename: str) -> bool:
        """
        حذف یک سند از سیستم
        
        Args:
            filename: نام فایل
            
        Returns:
            True اگر حذف موفق باشد
        """
        return self.vector_store.delete_document(filename)
    
    def get_documents_list(self) -> List[str]:
        """
        دریافت لیست اسناد ذخیره شده
        
        Returns:
            لیست نام فایل‌ها
        """
        return self.vector_store.get_documents_list()
    
    def get_document_count(self) -> int:
        """
        دریافت تعداد اسناد
        
        Returns:
            تعداد اسناد
        """
        return self.vector_store.get_document_count()
    
    def clear_all_documents(self) -> bool:
        """
        حذف تمام اسناد
        
        Returns:
            True اگر موفق باشد
        """
        return self.vector_store.clear_all()
    
    def health_check(self) -> dict:
        """
        بررسی سلامت سیستم RAG
        
        Returns:
            دیکشنری شامل وضعیت
        """
        embedding_health = self.embedding_service.health_check()
        vector_health = self.vector_store.health_check()
        
        # بررسی مدل اصلی
        llm_available = True
        try:
            # تست ساده
            self.llm.invoke("سلام")
        except Exception as e:
            llm_available = False
            logger.warning(f"مدل اصلی در دسترس نیست: {e}")
        
        return {
            'llm_model': self.model_name,
            'llm_available': llm_available,
            'embedding': embedding_health,
            'vector_store': vector_health,
            'document_count': self.get_document_count(),
            'active_sessions': len(self._conversations)
        }
