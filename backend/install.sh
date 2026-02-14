#!/bin/bash
echo "===================================="
echo "   نصب سیستم RAG فارسی"
echo "===================================="
echo ""

# بررسی Python
if ! command -v python3 &> /dev/null; then
    echo "[خطا] Python3 نصب نیست!"
    echo "لطفاً ابتدا Python 3.10+ را نصب کنید."
    exit 1
fi

echo "[1/4] ایجاد محیط مجازی..."
python3 -m venv venv
if [ $? -ne 0 ]; then
    echo "[خطا] خطا در ایجاد محیط مجازی"
    exit 1
fi

echo "[2/4] فعال‌سازی محیط مجازی..."
source venv/bin/activate

echo "[3/4] نصب وابستگی‌ها..."
pip install --upgrade pip
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "[خطا] خطا در نصب وابستگی‌ها"
    exit 1
fi

echo "[4/4] کپی فایل تنظیمات..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "فایل .env ایجاد شد. لطفاً تنظیمات را بررسی کنید."
fi

echo ""
echo "===================================="
echo "   نصب با موفقیت انجام شد!"
echo "===================================="
echo ""
echo "برای اجرای سرور، فایل run.sh را اجرا کنید"
echo "یا از دستور زیر استفاده کنید:"
echo ""
echo "  source venv/bin/activate"
echo "  python -m app.main"
echo ""
echo "سرور روی http://localhost:8000 اجرا خواهد شد."
echo ""
