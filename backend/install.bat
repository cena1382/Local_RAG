@echo off
echo ====================================
echo    نصب سیستم RAG فارسی
echo ====================================
echo.

REM بررسی Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [خطا] Python نصب نیست!
    echo لطفاً ابتدا Python 3.10+ را نصب کنید.
    pause
    exit /b 1
)

echo [1/4] ایجاد محیط مجازی...
python -m venv venv
if errorlevel 1 (
    echo [خطا] خطا در ایجاد محیط مجازی
    pause
    exit /b 1
)

echo [2/4] فعال‌سازی محیط مجازی...
call venv\Scripts\activate.bat

echo [3/4] نصب وابستگی‌ها...
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo [خطا] خطا در نصب وابستگی‌ها
    pause
    exit /b 1
)

echo [4/4] کپی فایل تنظیمات...
if not exist ".env" (
    copy .env.example .env
    echo فایل .env ایجاد شد. لطفاً تنظیمات را بررسی کنید.
)

echo.
echo ====================================
echo    نصب با موفقیت انجام شد!
echo ====================================
echo.
echo برای اجرای سرور، فایل run.bat را اجرا کنید
echo یا از دستور زیر استفاده کنید:
echo.
echo   venv\Scripts\activate
echo   python -m app.main
echo.
echo سرور روی http://localhost:8000 اجرا خواهد شد.
echo.
pause
