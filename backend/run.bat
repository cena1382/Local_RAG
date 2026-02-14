@echo off
echo ====================================
echo    سیستم RAG فارسی
echo ====================================
echo.

REM بررسی فعال بودن venv
if not exist "venv\Scripts\activate.bat" (
    echo [خطا] محیط مجازی یافت نشد!
    echo لطفاً ابتدا دستورات زیر را اجرا کنید:
    echo.
    echo   python -m venv venv
    echo   venv\Scripts\activate
    echo   pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

REM فعال‌سازی venv
call venv\Scripts\activate.bat

REM اجرای سرور
echo [اجرا] در حال راه‌اندازی سرور...
echo.
python -m app.main

pause
