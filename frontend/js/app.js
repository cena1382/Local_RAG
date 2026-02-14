/**
 * سیستم RAG فارسی - اسکریپت اصلی
 * مدیریت تعاملات کاربر و ارتباط با API
 */

// تنظیمات API
const API_BASE = '/api';

// وضعیت برنامه
const state = {
    sessionId: null,
    documents: [],
    isLoading: false,
    currentTheme: localStorage.getItem('theme') || 'light'
};

// المان‌های DOM
const elements = {
    // سایدبار
    sidebar: document.getElementById('sidebar'),
    sidebarToggle: document.getElementById('sidebarToggle'),
    menuToggle: document.getElementById('menuToggle'),
    documentsList: document.getElementById('documentsList'),
    uploadBtn: document.getElementById('uploadBtn'),
    fileInput: document.getElementById('fileInput'),
    
    // چت
    chatContainer: document.getElementById('chatContainer'),
    welcomeScreen: document.getElementById('welcomeScreen'),
    messagesContainer: document.getElementById('messagesContainer'),
    messageInput: document.getElementById('messageInput'),
    sendBtn: document.getElementById('sendBtn'),
    newChatBtn: document.getElementById('newChatBtn'),
    
    // مودال
    uploadModal: document.getElementById('uploadModal'),
    uploadZone: document.getElementById('uploadZone'),
    uploadProgress: document.getElementById('uploadProgress'),
    progressFill: document.getElementById('progressFill'),
    progressText: document.getElementById('progressText'),
    uploadList: document.getElementById('uploadList'),
    modalClose: document.getElementById('modalClose'),
    
    // سایر
    themeToggle: document.getElementById('themeToggle'),
    statusIndicator: document.getElementById('statusIndicator'),
    modelBadge: document.getElementById('modelBadge'),
    toastContainer: document.getElementById('toastContainer')
};

/**
 * کلاس مدیریت API
 */
class API {
    /**
     * ارسال درخواست به API
     */
    static async request(endpoint, options = {}) {
        try {
            const response = await fetch(`${API_BASE}${endpoint}`, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                }
            });
            
            if (!response.ok) {
                const error = await response.json().catch(() => ({}));
                throw new Error(error.detail || `خطای HTTP: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }
    
    /**
     * بررسی سلامت سیستم
     */
    static async healthCheck() {
        return this.request('/health');
    }
    
    /**
     * ارسال پیام چت
     */
    static async chat(message, sessionId = null) {
        return this.request('/chat', {
            method: 'POST',
            body: JSON.stringify({ message, session_id: sessionId })
        });
    }
    
    /**
     * آپلود فایل
     */
    static async uploadFile(file, onProgress) {
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            const xhr = new XMLHttpRequest();
            
            return new Promise((resolve, reject) => {
                xhr.upload.addEventListener('progress', (e) => {
                    if (e.lengthComputable && onProgress) {
                        onProgress(Math.round((e.loaded / e.total) * 100));
                    }
                });
                
                xhr.addEventListener('load', () => {
                    if (xhr.status === 200) {
                        resolve(JSON.parse(xhr.response));
                    } else {
                        reject(new Error(`خطای آپلود: ${xhr.status}`));
                    }
                });
                
                xhr.addEventListener('error', () => reject(new Error('خطای شبکه')));
                
                xhr.open('POST', `${API_BASE}/upload`);
                xhr.send(formData);
            });
        } catch (error) {
            throw error;
        }
    }
    
    /**
     * دریافت لیست اسناد
     */
    static async getDocuments() {
        return this.request('/documents');
    }
    
    /**
     * حذف سند
     */
    static async deleteDocument(filename) {
        return this.request(`/documents/${encodeURIComponent(filename)}`, {
            method: 'DELETE'
        });
    }
    
    /**
     * حذف تمام اسناد
     */
    static async clearDocuments() {
        return this.request('/documents', {
            method: 'DELETE'
        });
    }
}

/**
 * کلاس مدیریت Toast
 */
class Toast {
    static show(message, type = 'info', duration = 4000) {
        const icons = {
            success: '✅',
            error: '❌',
            warning: '⚠️',
            info: 'ℹ️'
        };
        
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <span class="toast-icon">${icons[type]}</span>
            <span class="toast-message">${message}</span>
            <button class="toast-close">×</button>
        `;
        
        elements.toastContainer.appendChild(toast);
        
        // رویداد بستن
        toast.querySelector('.toast-close').addEventListener('click', () => {
            toast.remove();
        });
        
        // حذف خودکار
        setTimeout(() => {
            toast.style.animation = 'slideIn 0.3s ease reverse';
            setTimeout(() => toast.remove(), 300);
        }, duration);
    }
}

/**
 * کلاس مدیریت پیام‌ها
 */
class MessageManager {
    /**
     * ایجاد پیام جدید
     */
    static create(content, type, sources = []) {
        const message = document.createElement('div');
        message.className = `message ${type}`;
        
        const time = new Date().toLocaleTimeString('fa-IR', {
            hour: '2-digit',
            minute: '2-digit'
        });
        
        const avatar = type === 'user' ? '👤' : '🤖';
        const sender = type === 'user' ? 'شما' : 'دستیار';
        
        // فرمت‌کردن متن
        const formattedContent = this.formatContent(content);
        
        message.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content">
                <div class="message-header">
                    <span class="message-sender">${sender}</span>
                    <span class="message-time">${time}</span>
                </div>
                <div class="message-text">${formattedContent}</div>
                ${sources.length > 0 ? this.createSourcesHTML(sources) : ''}
            </div>
        `;
        
        return message;
    }
    
    /**
     * فرمت‌کردن محتوای پیام
     */
    static formatContent(content) {
        // فرمت کد
        content = content.replace(
            /```(\w*)\n([\s\S]*?)```/g,
            '<pre><code class="language-$1">$2</code></pre>'
        );
        
        // فرمت کد inline
        content = content.replace(
            /`([^`]+)`/g,
            '<code>$1</code>'
        );
        
        // فرمت bold
        content = content.replace(
            /\*\*([^*]+)\*\*/g,
            '<strong>$1</strong>'
        );
        
        // فرمت italic
        content = content.replace(
            /\*([^*]+)\*/g,
            '<em>$1</em>'
        );
        
        // خط جدید
        content = content.replace(/\n/g, '<br>');
        
        return content;
    }
    
    /**
     * ایجاد HTML منابع
     */
    static createSourcesHTML(sources) {
        return `
            <div class="message-sources">
                <div class="message-sources-title">منابع:</div>
                <div class="source-tags">
                    ${sources.map(s => `<span class="source-tag">${s}</span>`).join('')}
                </div>
            </div>
        `;
    }
    
    /**
     * ایجاد نشانگر تایپ
     */
    static createTypingIndicator() {
        const message = document.createElement('div');
        message.className = 'message assistant';
        message.id = 'typing-indicator';
        
        message.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                <div class="message-header">
                    <span class="message-sender">دستیار</span>
                </div>
                <div class="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        `;
        
        return message;
    }
    
    /**
     * حذف نشانگر تایپ
     */
    static removeTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) indicator.remove();
    }
    
    /**
     * اسکرول به پایین
     */
    static scrollToBottom() {
        elements.messagesContainer.scrollTop = elements.messagesContainer.scrollHeight;
    }
}

/**
 * کلاس مدیریت اسناد
 */
class DocumentManager {
    /**
     * بارگذاری لیست اسناد
     */
    static async load() {
        try {
            const response = await API.getDocuments();
            state.documents = response.documents || [];
            this.render();
        } catch (error) {
            console.error('Error loading documents:', error);
        }
    }
    
    /**
     * رندر لیست اسناد
     */
    static render() {
        if (state.documents.length === 0) {
            elements.documentsList.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📄</div>
                    <div class="empty-state-text">هنوز سندی آپلود نشده</div>
                </div>
            `;
            return;
        }
        
        elements.documentsList.innerHTML = state.documents.map(doc => {
            const icon = this.getFileIcon(doc.filename);
            const size = this.formatSize(doc.file_size);
            
            return `
                <div class="document-item" data-filename="${doc.filename}">
                    <div class="document-icon">${icon}</div>
                    <div class="document-info">
                        <div class="document-name">${doc.filename}</div>
                        <div class="document-meta">${doc.chunks_count} قطعه • ${size}</div>
                    </div>
                    <button class="document-delete" data-filename="${doc.filename}" title="حذف">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="3 6 5 6 21 6"></polyline>
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                        </svg>
                    </button>
                </div>
            `;
        }).join('');
        
        // اضافه کردن رویداد حذف
        elements.documentsList.querySelectorAll('.document-delete').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                e.stopPropagation();
                const filename = btn.dataset.filename;
                await this.delete(filename);
            });
        });
    }
    
    /**
     * حذف سند
     */
    static async delete(filename) {
        try {
            await API.deleteDocument(filename);
            state.documents = state.documents.filter(d => d.filename !== filename);
            this.render();
            Toast.show(`سند "${filename}" حذف شد`, 'success');
        } catch (error) {
            Toast.show(`خطا در حذف سند: ${error.message}`, 'error');
        }
    }
    
    /**
     * دریافت آیکون فایل
     */
    static getFileIcon(filename) {
        const ext = filename.split('.').pop().toLowerCase();
        const icons = {
            pdf: '📕',
            txt: '📝',
            docx: '📘',
            md: '📓'
        };
        return icons[ext] || '📄';
    }
    
    /**
     * فرمت حجم فایل
     */
    static formatSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    }
}

/**
 * کلاس مدیریت آپلود
 */
class UploadManager {
    /**
     * آپلود فایل‌ها
     */
    static async uploadFiles(files) {
        elements.uploadList.innerHTML = '';
        elements.uploadProgress.hidden = false;
        
        for (const file of files) {
            const item = this.createUploadItem(file);
            elements.uploadList.appendChild(item);
            
            try {
                const result = await API.uploadFile(file, (progress) => {
                    item.querySelector('.upload-item-status').textContent = `${progress}%`;
                });
                
                if (result.success) {
                    item.querySelector('.upload-item-status').textContent = 
                        `✓ ${result.chunks_count} قطعه`;
                    item.querySelector('.upload-item-status').classList.add('success');
                    Toast.show(`سند "${file.name}" با موفقیت آپلود شد`, 'success');
                } else {
                    throw new Error(result.message);
                }
            } catch (error) {
                item.querySelector('.upload-item-status').textContent = '✖ خطا';
                item.querySelector('.upload-item-status').classList.add('error');
                Toast.show(`خطا در آپلود "${file.name}": ${error.message}`, 'error');
            }
        }
        
        elements.uploadProgress.hidden = true;
        await DocumentManager.load();
    }
    
    /**
     * ایجاد آیتم آپلود
     */
    static createUploadItem(file) {
        const item = document.createElement('div');
        item.className = 'upload-item';
        
        const icon = DocumentManager.getFileIcon(file.name);
        
        item.innerHTML = `
            <div class="upload-item-icon">${icon}</div>
            <div class="upload-item-info">
                <div class="upload-item-name">${file.name}</div>
                <div class="upload-item-status">در حال آپلود...</div>
            </div>
        `;
        
        return item;
    }
}

/**
 * مدیریت تم
 */
class ThemeManager {
    static init() {
        this.setTheme(state.currentTheme);
        elements.themeToggle.addEventListener('click', () => this.toggle());
    }
    
    static setTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        state.currentTheme = theme;
        localStorage.setItem('theme', theme);
    }
    
    static toggle() {
        const newTheme = state.currentTheme === 'light' ? 'dark' : 'light';
        this.setTheme(newTheme);
    }
}

/**
 * مدیریت رویدادها
 */
function initEventListeners() {
    // ارسال پیام
    elements.sendBtn.addEventListener('click', sendMessage);
    
    elements.messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // تنظیم ارتفاع input
    elements.messageInput.addEventListener('input', () => {
        elements.messageInput.style.height = 'auto';
        elements.messageInput.style.height = 
            Math.min(elements.messageInput.scrollHeight, 200) + 'px';
        
        elements.sendBtn.disabled = !elements.messageInput.value.trim();
    });
    
    // گفتگوی جدید
    elements.newChatBtn.addEventListener('click', () => {
        state.sessionId = null;
        elements.messagesContainer.innerHTML = '';
        elements.welcomeScreen.classList.remove('hidden');
    });
    
    // سایدبار
    elements.sidebarToggle.addEventListener('click', () => {
        elements.sidebar.classList.toggle('collapsed');
    });
    
    elements.menuToggle.addEventListener('click', () => {
        elements.sidebar.classList.toggle('active');
    });
    
    // آپلود
    elements.uploadBtn.addEventListener('click', () => {
        elements.uploadModal.classList.add('active');
    });
    
    elements.fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            UploadManager.uploadFiles(e.target.files);
        }
    });
    
    elements.uploadZone.addEventListener('click', () => {
        elements.fileInput.click();
    });
    
    // Drag & Drop
    elements.uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        elements.uploadZone.classList.add('dragover');
    });
    
    elements.uploadZone.addEventListener('dragleave', () => {
        elements.uploadZone.classList.remove('dragover');
    });
    
    elements.uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        elements.uploadZone.classList.remove('dragover');
        UploadManager.uploadFiles(e.dataTransfer.files);
    });
    
    // بستن مودال
    elements.modalClose.addEventListener('click', () => {
        elements.uploadModal.classList.remove('active');
    });
    
    elements.uploadModal.addEventListener('click', (e) => {
        if (e.target === elements.uploadModal) {
            elements.uploadModal.classList.remove('active');
        }
    });
    
    // Quick Actions
    document.querySelectorAll('.quick-action-card').forEach(card => {
        card.addEventListener('click', () => {
            const action = card.dataset.action;
            
            if (action === 'upload') {
                elements.uploadModal.classList.add('active');
            } else {
                const prompts = {
                    summarize: 'لطفاً خلاصه‌ای از اسناد آپلود شده ارائه بده',
                    analyze: 'لطفاً محتوای اسناد آپلود شده را تحلیل کن',
                    qa: 'چه اطلاعاتی در اسناد آپلود شده وجود دارد؟'
                };
                
                elements.messageInput.value = prompts[action] || '';
                elements.sendBtn.disabled = false;
                elements.messageInput.focus();
            }
        });
    });
}

/**
 * ارسال پیام
 */
async function sendMessage() {
    const message = elements.messageInput.value.trim();
    if (!message || state.isLoading) return;
    
    state.isLoading = true;
    elements.sendBtn.disabled = true;
    elements.messageInput.value = '';
    elements.messageInput.style.height = 'auto';
    
    // پنهان کردن صفحه خوش‌آمدگویی
    elements.welcomeScreen.classList.add('hidden');
    
    // نمایش پیام کاربر
    const userMessage = MessageManager.create(message, 'user');
    elements.messagesContainer.appendChild(userMessage);
    MessageManager.scrollToBottom();
    
    // نمایش نشانگر تایپ
    const typingIndicator = MessageManager.createTypingIndicator();
    elements.messagesContainer.appendChild(typingIndicator);
    MessageManager.scrollToBottom();
    
    try {
        const response = await API.chat(message, state.sessionId);
        
        // حذف نشانگر تایپ
        MessageManager.removeTypingIndicator();
        
        // نمایش پاسخ
        const assistantMessage = MessageManager.create(
            response.response,
            'assistant',
            response.sources
        );
        elements.messagesContainer.appendChild(assistantMessage);
        
        // ذخیره session ID
        state.sessionId = response.session_id;
        
        MessageManager.scrollToBottom();
        
    } catch (error) {
        MessageManager.removeTypingIndicator();
        Toast.show(`خطا در دریافت پاسخ: ${error.message}`, 'error');
    }
    
    state.isLoading = false;
}

/**
 * بررسی وضعیت سیستم
 */
async function checkHealth() {
    try {
        const health = await API.healthCheck();
        
        elements.statusIndicator.querySelector('.status-text').textContent = 
            health.ollama_status === 'connected' ? 'متصل' : 'قطع';
        
        elements.statusIndicator.classList.toggle(
            'disconnected',
            health.ollama_status !== 'connected'
        );
        
        if (health.llm_available === false) {
            Toast.show('مدل زبانی در دسترس نیست', 'warning');
        }
        
    } catch (error) {
        elements.statusIndicator.classList.add('disconnected');
        elements.statusIndicator.querySelector('.status-text').textContent = 'قطع';
    }
}

/**
 * مقداردهی اولیه
 */
async function init() {
    // تنظیم تم
    ThemeManager.init();
    
    // رویدادها
    initEventListeners();
    
    // بارگذاری اسناد
    await DocumentManager.load();
    
    // بررسی سلامت
    await checkHealth();
    
    // بررسی دوره‌ای سلامت
    setInterval(checkHealth, 30000);
    
    console.log('🚀 سیستم RAG فارسی آماده است');
}

// شروع برنامه
document.addEventListener('DOMContentLoaded', init);
