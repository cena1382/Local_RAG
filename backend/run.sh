#!/bin/bash
echo "===================================="
echo "   سیستم RAG فارسی"
echo "===================================="
echo ""

# بررسی فعال بودن venv
if [ ! -f "venv/bin/activate" ]; then
    echo "[خطا] محیط مجازی یافت نشد!"
    echo "لطفاً ابتدا دستورات زیر را اجرا کنید:"
    echo ""
    echo "  python3 -m venv venv"
    echo "  source venv/bin/activate"
    echo "  pip install -r requirements.txt"
    echo ""
    exit 1
fi

# فعال‌سازی venv
source venv/bin/activate

# اجرای سرور
echo "[اجرا] در حال راه‌اندازی سرور..."
echo ""
python -m app.main
